"""Telegram command handlers."""
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from telegram.client import TelegramClient
    from core.state import StateManager
    from trader.manager import TradingManager

logger = logging.getLogger("degen_sniper.telegram.commands")


class CommandHandler:
    """Handles Telegram commands."""
    
    def __init__(
        self,
        telegram_client: "TelegramClient",
        state_manager: "StateManager",
        trading_manager: "TradingManager"
    ):
        """
        Initialize command handler.
        
        Args:
            telegram_client: Telegram client instance
            state_manager: State manager instance
            trading_manager: Trading manager instance
        """
        self.telegram = telegram_client
        self.state = state_manager
        self.trading = trading_manager
        self._register_commands()
    
    def _register_commands(self):
        """Register all command handlers."""
        self.telegram.register_command("start", self.handle_start)
        self.telegram.register_command("run", self.handle_run)
        self.telegram.register_command("pause", self.handle_pause)
        self.telegram.register_command("resume", self.handle_resume)
        self.telegram.register_command("stop", self.handle_stop)
        self.telegram.register_command("status", self.handle_status)
        self.telegram.register_command("stats", self.handle_stats)
        self.telegram.register_command("positions", self.handle_positions)
        self.telegram.register_command("help", self.handle_help)
    
    async def handle_start(self, args: str):
        """Handle /start command - initialize bot."""
        if self.state.is_running():
            await self.telegram.send_message(
                "✅ *Bot is already running*\n\n"
                "Use /status to check current status\n"
                "Use /stop to stop the bot",
                parse_mode="Markdown"
            )
            return
        
        # Initialize bot components
        try:
            await self.trading.start()
            
            # Check wallet balance before starting
            balance = await self.trading.wallet.get_balance()
            min_required = 0.02  # Minimum 0.02 SOL
            
            if balance < min_required:
                await self.telegram.send_message(
                    f"⚠️ *Insufficient Balance*\n\n"
                    f"Current Balance: {balance:.6f} SOL\n"
                    f"Minimum Required: {min_required:.6f} SOL\n\n"
                    f"*Bot will not start trading until balance is sufficient.*\n\n"
                    f"Please add more SOL to your wallet and try again.",
                    parse_mode="Markdown"
                )
                await self.trading.stop()
                logger.warning(f"Bot start cancelled: insufficient balance ({balance} SOL)")
                return
            
            self.state.start()
            
            await self.telegram.send_message(
                f"🚀 *Bot Started Successfully*\n\n"
                f"✅ Trading manager initialized\n"
                f"✅ Scanner ready\n"
                f"✅ Wallet connected\n"
                f"💰 Balance: {balance:.6f} SOL\n\n"
                f"*Status:* RUNNING\n"
                f"Bot is now scanning for tokens and ready to trade.\n\n"
                f"Use /status to check stats\n"
                f"Use /pause to pause trading",
                parse_mode="Markdown"
            )
            logger.info("Bot started via Telegram /start command")
        except Exception as e:
            logger.error(f"Error starting bot: {e}", exc_info=True)
            await self.telegram.send_message(
                f"❌ *Error starting bot*\n\n{str(e)}\n\nPlease check logs.",
                parse_mode="Markdown"
            )
    
    async def handle_run(self, args: str):
        """Handle /run command - resume if paused."""
        if self.state.is_running():
            await self.telegram.send_message("⚠️ Bot is already running")
            return
        
        if self.state.is_stopped():
            await self.telegram.send_message(
                "⚠️ Bot is stopped. Use /start to initialize the bot first."
            )
            return
        
        self.state.resume()
        await self.telegram.send_message(
            "▶️ *Bot Resumed*\n\nScanner active. Trading enabled.",
            parse_mode="Markdown"
        )
        logger.info("Bot resumed via Telegram command")
    
    async def handle_pause(self, args: str):
        """Handle /pause command."""
        if not self.state.is_running():
            await self.telegram.send_message("⚠️ Bot is not running")
            return
        
        self.state.pause()
        await self.telegram.send_message("⏸️ Bot paused. Trading suspended.")
        logger.info("Bot paused via Telegram command")
    
    async def handle_resume(self, args: str):
        """Handle /resume command."""
        if not self.state.is_paused():
            await self.telegram.send_message("⚠️ Bot is not paused")
            return
        
        self.state.resume()
        await self.telegram.send_message("▶️ Bot resumed. Trading active.")
        logger.info("Bot resumed via Telegram command")
    
    async def handle_stop(self, args: str):
        """Handle /stop command."""
        self.state.stop()
        await self.telegram.send_message("🛑 Bot stopped safely")
        logger.info("Bot stopped via Telegram command")
    
    async def handle_status(self, args: str):
        """Handle /status command."""
        from telegram.formatter import format_status
        
        # Get stats
        storage = self.trading.storage
        total_pnl = storage.get_total_pnl()
        today_trades = storage.get_today_trade_count()
        open_positions = len(storage.get_open_positions())
        daily_limit = self.trading.risk_manager.daily_limit
        
        message = format_status(
            self.state.state.value,
            total_pnl,
            today_trades,
            open_positions,
            daily_limit
        )
        await self.telegram.send_message(message, parse_mode="Markdown")
    
    async def handle_stats(self, args: str):
        """Handle /stats command - show detailed statistics."""
        from telegram.formatter import format_stats
        
        storage = self.trading.storage
        
        # Get comprehensive stats
        total_pnl = storage.get_total_pnl()
        today_trades = storage.get_today_trade_count()
        open_positions = len(storage.get_open_positions())
        daily_limit = self.trading.risk_manager.daily_limit
        
        # Get wallet balance
        try:
            balance = await self.trading.wallet.get_balance()
        except:
            balance = 0.0
        
        # Get closed positions stats
        try:
            from datetime import datetime
            today = datetime.now().date().isoformat()
            with storage._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_trades,
                        SUM(CASE WHEN profit_loss > 0 THEN 1 ELSE 0 END) as wins,
                        SUM(CASE WHEN profit_loss <= 0 THEN 1 ELSE 0 END) as losses,
                        SUM(profit_loss) as total_pnl,
                        AVG(profit_loss) as avg_pnl
                    FROM positions
                    WHERE status = 'closed'
                """)
                result = cursor.fetchone()
                
                total_closed = result["total_trades"] if result else 0
                wins = result["wins"] if result else 0
                losses = result["losses"] if result else 0
                avg_pnl = result["avg_pnl"] if result else 0.0
        except:
            total_closed = 0
            wins = 0
            losses = 0
            avg_pnl = 0.0
        
        win_rate = (wins / total_closed * 100) if total_closed > 0 else 0
        
        message = format_stats(
            self.state.state.value,
            total_pnl,
            today_trades,
            open_positions,
            daily_limit,
            balance,
            total_closed,
            wins,
            losses,
            win_rate,
            avg_pnl
        )
        await self.telegram.send_message(message, parse_mode="Markdown")
    
    async def handle_positions(self, args: str):
        """Handle /positions command."""
        from telegram.formatter import format_positions
        
        storage = self.trading.storage
        positions = storage.get_open_positions()
        
        # Get current prices if available
        current_prices = {}
        for pos in positions:
            try:
                price = await self.trading.position_manager.get_current_price(pos["token_address"])
                if price:
                    current_prices[pos["token_address"]] = price
            except:
                pass
        
        message = format_positions(positions, current_prices)
        await self.telegram.send_message(message, parse_mode="Markdown")
    
    async def handle_help(self, args: str):
        """Handle /help command."""
        help_text = """
🤖 *Degen Sniper Bot Commands*

*/start* - Initialize and start the bot
*/run* - Resume trading if paused
*/pause* - Pause all trading
*/resume* - Resume trading
*/stop* - Stop the bot safely
*/status* - Show current bot status
*/stats* - Show detailed statistics
*/positions* - Show open positions
*/help* - Show this help message

*Note:* Bot only starts trading after /start command.
"""
        await self.telegram.send_message(help_text, parse_mode="Markdown")

