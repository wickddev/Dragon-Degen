"""Main entry point for the Degen Sniper bot."""
import asyncio
import signal
import sys
import os
import logging

# Add current directory to Python path (for Railway deployment)
# This ensures local packages (core, telegram, scanner, trader) can be imported
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

# Verify core module can be imported
try:
    import core
    import core.errors
except ImportError as e:
    print(f"❌ Failed to import core module: {e}")
    print(f"Current directory: {current_dir}")
    print(f"Python path: {sys.path}")
    print(f"Files in current dir: {os.listdir(current_dir) if os.path.exists(current_dir) else 'N/A'}")
    raise

from config import Config
from core.logging_setup import setup_logging
from core.storage import Storage
from core.state import StateManager
from core.errors import ConfigurationError
from telegram.client import TelegramClient
from telegram.commands import CommandHandler
from scanner.pipeline import ScannerPipeline
from trader.wallet import Wallet
from trader.risk import RiskManager
from trader.manager import TradingManager


logger = logging.getLogger("degen_sniper.main")


class Bot:
    """Main bot orchestrator."""
    
    def __init__(self):
        """Initialize the bot."""
        # Config should already be loaded in main()
        
        # Initialize components
        self.storage = Storage()
        self.state_manager = StateManager(self.storage)
        
        # Wallet and trading
        self.wallet = Wallet(Config.PRIVATE_KEY, Config.get_rpc_http_url())
        self.risk_manager = RiskManager(
            self.storage,
            **Config.get_risk_config()
        )
        
        # Telegram
        self.telegram = TelegramClient(Config.TELEGRAM_TOKEN, Config.TELEGRAM_CHAT_ID)
        
        # Scanner (optimized for instant sniping with security checks)
        self.scanner = ScannerPipeline(
            Config.get_rpc_wss_url(),
            Config.get_rpc_http_url(),  # Needed for security checks (honeypot, blacklist)
            filter_config=Config.get_filter_config()
        )
        
        # Trading manager
        self.trading_manager = TradingManager(
            self.storage,
            self.state_manager,
            self.wallet,
            self.risk_manager,
            telegram_notify=self.telegram.send_message
        )
        
        # Command handler
        self.command_handler = CommandHandler(
            self.telegram,
            self.state_manager,
            self.trading_manager
        )
        
        self._shutdown_event = asyncio.Event()
    
    async def start(self):
        """Start the bot."""
        logger.info("Starting Degen Sniper bot...")
        
        try:
            # Start Telegram
            await self.telegram.start()
            asyncio.create_task(self.telegram.poll_updates())
            
            # Don't start trading manager yet - wait for /start command
            # Bot starts in STOPPED state
            
            # Send ready notification
            await self.telegram.send_message(
                "🤖 *Bot Ready*\n\n"
                "Bot is initialized and waiting for commands.\n\n"
                "Use /start to initialize and begin trading\n"
                "Use /status to check bot status\n"
                "Use /help for all commands",
                parse_mode="Markdown"
            )
            
            logger.info("Bot initialized and waiting for /start command")
            
            # Main loop
            await self._main_loop()
            
        except Exception as e:
            logger.critical(f"Fatal error starting bot: {e}", exc_info=True)
            raise
    
    async def _main_loop(self):
        """Main bot loop."""
        scanner_started = False
        
        while not self._shutdown_event.is_set():
            try:
                # Check state and manage scanner
                if self.state_manager.is_running() and not scanner_started:
                    await self.scanner.start()
                    scanner_started = True
                    self.scanner.set_token_callback(self.trading_manager.handle_token)
                    logger.info("Scanner started")
                
                elif not self.state_manager.is_running() and scanner_started:
                    await self.scanner.stop()
                    scanner_started = False
                    logger.info("Scanner stopped")
                
                # Small delay
                await asyncio.sleep(1)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in main loop: {e}")
                await asyncio.sleep(5)
    
    async def stop(self):
        """Stop the bot gracefully."""
        logger.info("Stopping bot...")
        
        self._shutdown_event.set()
        
        # Stop scanner
        if self.scanner.is_running():
            await self.scanner.stop()
        
        # Stop trading manager
        await self.trading_manager.stop()
        
        # Stop Telegram
        await self.telegram.stop()
        
        logger.info("Bot stopped")
    
    def setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown."""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, shutting down...")
            asyncio.create_task(self.stop())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)


async def main():
    """Main entry point."""
    # Load config first (needed for log level)
    try:
        Config.load()
    except ConfigurationError as e:
        print(f"Configuration error: {e}")
        sys.exit(1)
    
    # Setup logging
    logger_instance = setup_logging(Config.LOG_LEVEL)
    
    # Create and start bot
    bot = Bot()
    bot.setup_signal_handlers()
    
    try:
        await bot.start()
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt")
    except Exception as e:
        logger.critical(f"Fatal error: {e}", exc_info=True)
    finally:
        await bot.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nShutting down...")
        sys.exit(0)

