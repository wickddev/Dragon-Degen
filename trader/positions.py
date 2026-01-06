"""Position management and auto-closing."""
import asyncio
import logging
from typing import List, Dict, Any, Optional, Callable

from core.storage import Storage
from trader.quotes import QuoteProvider
from trader.executor import TradeExecutor
from trader.risk import RiskManager


logger = logging.getLogger("degen_sniper.trader.positions")


class PositionManager:
    """Manages open positions and auto-closing."""
    
    def __init__(
        self,
        storage: Storage,
        quote_provider: QuoteProvider,
        executor: TradeExecutor,
        risk_manager: RiskManager,
        telegram_notify: Optional[Callable] = None
    ):
        """
        Initialize position manager.
        
        Args:
            storage: Storage instance
            quote_provider: Quote provider instance
            executor: Trade executor instance
            risk_manager: Risk manager instance
            telegram_notify: Optional callback for Telegram notifications
        """
        self.storage = storage
        self.quote_provider = quote_provider
        self.executor = executor
        self.risk_manager = risk_manager
        self.telegram_notify = telegram_notify
        self._monitoring = False
        self._monitor_task: Optional[asyncio.Task] = None
    
    async def start(self):
        """Start position monitoring."""
        if self._monitoring:
            return
        
        self._monitoring = True
        self._monitor_task = asyncio.create_task(self._monitor_positions())
        logger.info("Position manager started")
    
    async def stop(self):
        """Stop position monitoring."""
        self._monitoring = False
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
        logger.info("Position manager stopped")
    
    async def get_current_price(self, token_address: str) -> Optional[float]:
        """Get current price for a token."""
        return await self.quote_provider.get_price(token_address)
    
    async def _monitor_positions(self):
        """Monitor open positions and auto-close when conditions are met."""
        while self._monitoring:
            try:
                open_positions = self.storage.get_open_positions()
                
                for position in open_positions:
                    token_address = position["token_address"]
                    entry_price = position["entry_price"]
                    entry_amount_tokens = position["entry_amount_tokens"]
                    
                    # Get current price
                    current_price = await self.get_current_price(token_address)
                    if not current_price:
                        logger.debug(f"Price unavailable for {token_address}, skipping")
                        continue
                    
                    # Check exit conditions
                    exit_reason = self.risk_manager.get_exit_reason(entry_price, current_price)
                    if exit_reason:
                        logger.info(
                            f"Exit condition met for {token_address}: {exit_reason} "
                            f"(entry: {entry_price}, current: {current_price})"
                        )
                        await self.close_position(token_address, exit_reason)
                        continue  # Skip rug check if already closing
                    
                    # Rug detection: Check if price dropped significantly (>50%)
                    if current_price > 0 and entry_price > 0:
                        price_change_pct = ((current_price - entry_price) / entry_price) * 100
                        if price_change_pct < -50:  # Price dropped more than 50%
                            logger.warning(f"🚨 Possible rug detected for {token_address}: {price_change_pct:.2f}% drop")
                            await self.close_position(token_address, "rug_detection")
                
                # Check every 2 seconds for faster exit detection (optimized for speed)
                await asyncio.sleep(2)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error monitoring positions: {e}")
                await asyncio.sleep(5)
    
    async def close_position(
        self,
        token_address: str,
        reason: str = "manual"
    ) -> bool:
        """
        Close a position.
        
        Args:
            token_address: Token address
            reason: Reason for closing
        
        Returns:
            True if successful
        """
        try:
            # Get position
            positions = self.storage.get_open_positions()
            position = next(
                (p for p in positions if p["token_address"] == token_address),
                None
            )
            
            if not position:
                logger.warning(f"No open position found for {token_address}")
                return False
            
            entry_amount_tokens = position["entry_amount_tokens"]
            
            # Execute SELL
            logger.info(f"Closing position: {token_address} ({reason})")
            tx_hash = await self.executor.execute_sell(token_address, entry_amount_tokens)
            
            if not tx_hash:
                logger.error(f"Failed to execute SELL for {token_address}")
                return False
            
            # Get current price for PnL calculation
            current_price = await self.get_current_price(token_address)
            if not current_price:
                # Estimate from transaction if possible
                current_price = position["entry_price"]  # Fallback
            
            # Calculate exit amount (estimate)
            exit_amount_sol = entry_amount_tokens * current_price
            
            # Update position in storage
            self.storage.close_position(
                token_address,
                current_price,
                exit_amount_sol,
                tx_hash
            )
            
            # Save trade record
            profit_loss = exit_amount_sol - position["entry_amount_sol"]
            self.storage.save_trade(
                token_address=token_address,
                action="SELL",
                amount_sol=exit_amount_sol,
                tx_hash=tx_hash,
                token_symbol=position.get("token_symbol"),
                token_name=position.get("token_name"),
                amount_tokens=entry_amount_tokens,
                price=current_price,
                status="completed",
                profit_loss=profit_loss,
                notes=f"Auto-closed: {reason}"
            )
            
            # Send Telegram notification
            if self.telegram_notify:
                from telegram.formatter import format_trade_notification
                token_symbol = position.get("token_symbol", "UNKNOWN")
                message = format_trade_notification(
                    "SELL",
                    token_symbol,
                    token_address,
                    exit_amount_sol,
                    tx_hash,
                    profit_loss
                )
                await self.telegram_notify(message, parse_mode="Markdown")
                logger.info(f"Sent SELL notification to Telegram for {token_symbol}")
            
            logger.info(
                f"✅ Position closed: {token_address} | "
                f"P&L: {profit_loss:.6f} SOL ({profit_loss/position['entry_amount_sol']*100:.2f}%) | "
                f"TX: {tx_hash} | Reason: {reason}"
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Error closing position {token_address}: {e}")
            return False
    
    def get_open_positions(self) -> List[Dict[str, Any]]:
        """Get all open positions."""
        return self.storage.get_open_positions()

