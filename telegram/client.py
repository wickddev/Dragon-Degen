"""Telegram bot client for remote control."""
import aiohttp
import asyncio
from typing import Optional, Callable, Dict, Any
import logging

from core.errors import TelegramError


logger = logging.getLogger("degen_sniper.telegram")


class TelegramClient:
    """Simple HTTP-based Telegram bot client."""
    
    def __init__(self, token: str, chat_id: str):
        """
        Initialize Telegram client.
        
        Args:
            token: Telegram bot token
            chat_id: Chat ID to send messages to
        """
        self.token = token
        self.chat_id = chat_id
        self.base_url = f"https://api.telegram.org/bot{token}"
        self.session: Optional[aiohttp.ClientSession] = None
        self.command_handlers: Dict[str, Callable] = {}
        self._update_offset = 0
        self._running = False
    
    async def start(self):
        """Start the Telegram client and begin polling."""
        self.session = aiohttp.ClientSession()
        self._running = True
        logger.info("Telegram client started")
    
    async def stop(self):
        """Stop the Telegram client."""
        self._running = False
        if self.session:
            await self.session.close()
        logger.info("Telegram client stopped")
    
    async def send_message(self, text: str, parse_mode: Optional[str] = None) -> bool:
        """
        Send a message to the chat.
        
        Args:
            text: Message text
            parse_mode: Optional parse mode (e.g., "Markdown")
        
        Returns:
            True if successful
        """
        if not self.session:
            raise TelegramError("Client not started")
        
        url = f"{self.base_url}/sendMessage"
        data = {
            "chat_id": self.chat_id,
            "text": text
        }
        if parse_mode:
            data["parse_mode"] = parse_mode
        
        try:
            async with self.session.post(url, json=data, timeout=aiohttp.ClientTimeout(total=5)) as response:
                if response.status == 200:
                    return True
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to send message: {response.status} - {error_text}")
                    return False
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return False
    
    def register_command(self, command: str, handler: Callable):
        """
        Register a command handler.
        
        Args:
            command: Command name (without /)
            handler: Async function to handle the command
        """
        self.command_handlers[command] = handler
        logger.debug(f"Registered command handler: /{command}")
    
    async def _get_updates(self) -> list:
        """Get updates from Telegram."""
        if not self.session:
            return []
        
        url = f"{self.base_url}/getUpdates"
        params = {
            "offset": self._update_offset + 1,
            "timeout": 10
        }
        
        try:
            async with self.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=15)) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get("ok"):
                        return data.get("result", [])
                return []
        except Exception as e:
            logger.debug(f"Error getting updates: {e}")
            return []
    
    async def _process_update(self, update: Dict[str, Any]):
        """Process a single update."""
        message = update.get("message", {})
        if not message:
            return
        
        text = message.get("text", "").strip()
        if not text.startswith("/"):
            return
        
        # Parse command
        parts = text.split(maxsplit=1)
        command = parts[0][1:].lower()  # Remove / and convert to lowercase
        args = parts[1] if len(parts) > 1 else ""
        
        # Find handler
        handler = self.command_handlers.get(command)
        if handler:
            try:
                await handler(args)
            except Exception as e:
                logger.error(f"Error handling command /{command}: {e}")
                await self.send_message(f"❌ Error executing command: {e}")
        else:
            await self.send_message(f"❓ Unknown command: /{command}")
    
    async def poll_updates(self):
        """Poll for updates and process commands."""
        while self._running:
            try:
                updates = await self._get_updates()
                for update in updates:
                    self._update_offset = update.get("update_id", 0)
                    await self._process_update(update)
            except Exception as e:
                logger.error(f"Error in update polling: {e}")
                await asyncio.sleep(1)
            
            # Small delay to avoid hammering the API
            await asyncio.sleep(0.5)

