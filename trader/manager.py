"""Trading manager - orchestrates the trading lifecycle."""
import asyncio
import logging
from typing import Optional, Callable, Dict, Any

from core.storage import Storage
from core.state import StateManager
from trader.wallet import Wallet
from trader.risk import RiskManager
from trader.quotes import QuoteProvider
from trader.executor import TradeExecutor
from trader.positions import PositionManager


logger = logging.getLogger("degen_sniper.trader.manager")


class TradingManager:
    """Orchestrates trading operations."""
    
    def __init__(
        self,
        storage: Storage,
        state_manager: StateManager,
        wallet: Wallet,
        risk_manager: RiskManager,
        telegram_notify: Optional[Callable[[str], None]] = None
    ):
        """
        Initialize trading manager.
        
        Args:
            storage: Storage instance
            state_manager: State manager instance
            wallet: Wallet instance
            risk_manager: Risk manager instance
            telegram_notify: Optional callback for Telegram notifications
        """
        self.storage = storage
        self.state = state_manager
        self.wallet = wallet
        self.risk_manager = risk_manager
        
        # Initialize components
        self.quote_provider = QuoteProvider(wallet.rpc_url)
        self.executor = TradeExecutor(wallet, wallet.rpc_url)
        self.position_manager = PositionManager(
            storage,
            self.quote_provider,
            self.executor,
            risk_manager,
            telegram_notify=telegram_notify
        )
        
        self.telegram_notify = telegram_notify
        self._running = False
        self.wallet = wallet  # Expose wallet for commands
    
    async def start(self):
        """Start trading manager."""
        await self.wallet.connect()
        await self.quote_provider.start()
        await self.executor.start()
        await self.position_manager.start()
        self._running = True
        logger.info("Trading manager started")
    
    async def stop(self):
        """Stop trading manager."""
        self._running = False
        await self.position_manager.stop()
        await self.executor.stop()
        await self.quote_provider.stop()
        await self.wallet.disconnect()
        logger.info("Trading manager stopped")
    
    async def handle_token(self, token_data: Dict[str, Any]):
        """
        Handle a new token that passed filters.
        
        Args:
            token_data: Token information dictionary
        """
        # Check if bot is running
        if not self.state.is_running():
            logger.debug("Bot not running, ignoring token")
            return
        
        # Check risk limits
        can_trade, reason = self.risk_manager.can_trade()
        if not can_trade:
            logger.info(f"Cannot trade: {reason}")
            return
        
        token_address = token_data.get("address")
        if not token_address:
            logger.error("Token data missing address")
            return
        
        token_symbol = token_data.get("symbol", "UNKNOWN")
        token_name = token_data.get("name", "Unknown Token")
        
        logger.info(f"Processing token: {token_symbol} ({token_address})")
        
        try:
            # Check wallet balance before trading
            balance = await self.wallet.get_balance()
            min_required = 0.02  # Minimum 0.02 SOL (0.01 for trade + 0.01 for gas)
            
            if balance < min_required:
                error_msg = (
                    f"⚠️ *Insufficient Balance*\n\n"
                    f"Current Balance: {balance:.6f} SOL\n"
                    f"Minimum Required: {min_required:.6f} SOL\n\n"
                    f"Please add more SOL to your wallet to continue trading."
                )
                logger.warning(f"Insufficient balance: {balance} SOL (required: {min_required} SOL)")
                
                # Notify via Telegram
                if self.telegram_notify:
                    from telegram.formatter import format_error_message
                    await self.telegram_notify(format_error_message(error_msg), parse_mode="Markdown")
                return
            
            # Calculate position size
            position_size = self.risk_manager.get_position_size(balance)
            
            # Get quote first to calculate expected tokens
            quote = await self.quote_provider.get_quote(token_address, position_size, buy=True)
            
            # Execute BUY
            logger.info(f"Executing BUY: {position_size} SOL for {token_symbol}")
            tx_hash = await self.executor.execute_buy(token_address, position_size)
            
            if not tx_hash:
                logger.error(f"BUY execution failed for {token_address}")
                return
            
            # Calculate entry price and token amount from quote
            if quote and quote.get("output_amount"):
                output_lamports = int(quote["output_amount"])
                amount_tokens = output_lamports / 1_000_000  # Assuming 6 decimals
                entry_price = position_size / amount_tokens if amount_tokens > 0 else 0.0001
            else:
                # Fallback: get price and estimate
                entry_price = await self.quote_provider.get_price(token_address)
                if not entry_price:
                    entry_price = 0.0001
                amount_tokens = position_size / entry_price if entry_price > 0 else 0
            
            # Create position
            position_id = self.storage.create_position(
                token_address=token_address,
                entry_price=entry_price,
                entry_amount_sol=position_size,
                entry_amount_tokens=amount_tokens,
                entry_tx_hash=tx_hash,
                token_symbol=token_symbol,
                token_name=token_name
            )
            
            # Save trade record
            self.storage.save_trade(
                token_address=token_address,
                action="BUY",
                amount_sol=position_size,
                tx_hash=tx_hash,
                token_symbol=token_symbol,
                token_name=token_name,
                amount_tokens=amount_tokens,
                price=entry_price,
                status="completed"
            )
            
            # Record trade in risk manager
            self.risk_manager.record_trade()
            
            # Notify via Telegram
            if self.telegram_notify:
                from telegram.formatter import format_trade_notification
                message = format_trade_notification(
                    "BUY",
                    token_symbol,
                    token_address,
                    position_size,
                    tx_hash
                )
                await self.telegram_notify(message, parse_mode="Markdown")
                logger.info(f"Sent BUY notification to Telegram for {token_symbol}")
            
            logger.info(
                f"✅ Position opened: {token_symbol} | "
                f"Size: {position_size:.6f} SOL | TX: {tx_hash}"
            )
            
        except Exception as e:
            logger.error(f"Error handling token {token_address}: {e}", exc_info=True)
            if self.telegram_notify:
                from telegram.formatter import format_error_message
                await self.telegram_notify(format_error_message(str(e)), parse_mode="Markdown")

