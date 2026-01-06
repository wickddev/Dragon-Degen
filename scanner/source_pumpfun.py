"""Pump.fun token scanner using WebSocket and API."""
import asyncio
import json
import logging
from typing import Optional, Callable, Dict, Any
import aiohttp
import websockets
from websockets.exceptions import ConnectionClosed

from core.errors import ScannerError
from core.utils import retry_async


logger = logging.getLogger("degen_sniper.scanner")


class PumpFunScanner:
    """Scans for new tokens on Pump.fun."""
    
    def __init__(self, rpc_wss_url: str):
        """
        Initialize Pump.fun scanner.
        
        Args:
            rpc_wss_url: WebSocket RPC URL for Solana
        """
        self.rpc_wss_url = rpc_wss_url
        self.ws: Optional[websockets.WebSocketClientProtocol] = None
        self.session: Optional[aiohttp.ClientSession] = None
        self._running = False
        self._token_callback: Optional[Callable] = None
        self.pumpfun_api_url = "https://frontend-api.pump.fun"
    
    def set_token_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """
        Set callback for when new tokens are detected.
        
        Args:
            callback: Async function that receives token data
        """
        self._token_callback = callback
    
    async def start(self):
        """Start scanning for new tokens."""
        self._running = True
        self.session = aiohttp.ClientSession()
        logger.info("Starting Pump.fun scanner")
        
        # Start both polling and WebSocket monitoring
        asyncio.create_task(self._poll_new_tokens())
        asyncio.create_task(self._monitor_websocket())
    
    async def stop(self):
        """Stop scanning."""
        self._running = False
        if self.ws:
            try:
                await self.ws.close()
            except:
                pass
        if self.session:
            await self.session.close()
        logger.info("Pump.fun scanner stopped")
    
    @retry_async(max_attempts=3, delay=2.0)
    async def _fetch_recent_tokens(self) -> list:
        """
        Fetch recent tokens from Pump.fun API.
        
        Returns:
            List of token data dictionaries
        """
        if not self.session:
            return []
        
        try:
            # Pump.fun API endpoint for recent tokens
            url = f"{self.pumpfun_api_url}/coins"
            params = {
                "limit": 50,
                "offset": 0,
                "sort": "created_timestamp",
                "order": "desc"
            }
            
            async with self.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as response:
                if response.status == 200:
                    data = await response.json()
                    tokens = []
                    
                    for token in data.get("results", []):
                        token_info = {
                            "address": token.get("mint"),
                            "symbol": token.get("symbol", "UNKNOWN"),
                            "name": token.get("name", "Unknown Token"),
                            "launch_time": token.get("created_timestamp"),
                            "liquidity": float(token.get("usd_market_cap", 0)) / 100,  # Rough estimate
                            "market_cap": float(token.get("usd_market_cap", 0)),
                            "price": float(token.get("usd_market_cap", 0)) / float(token.get("complete", 1)) if token.get("complete") else 0,
                            "complete": token.get("complete", False)
                        }
                        tokens.append(token_info)
                    
                    return tokens
                else:
                    logger.warning(f"Pump.fun API returned status {response.status}")
                    return []
        except Exception as e:
            logger.error(f"Error fetching tokens from Pump.fun: {e}")
            return []
    
    async def _poll_new_tokens(self):
        """Poll for new tokens periodically."""
        last_seen_addresses = set()
        
        while self._running:
            try:
                tokens = await self._fetch_recent_tokens()
                
                for token in tokens:
                    token_address = token.get("address")
                    if not token_address:
                        continue
                    
                    # Only process new tokens we haven't seen
                    if token_address not in last_seen_addresses:
                        # Only process very new tokens (within last 5 minutes)
                        from datetime import datetime
                        launch_time = token.get("launch_time")
                        if launch_time:
                            try:
                                if isinstance(launch_time, str):
                                    launch_dt = datetime.fromisoformat(launch_time.replace('Z', '+00:00'))
                                else:
                                    launch_dt = datetime.fromtimestamp(launch_time)
                                
                                age_seconds = (datetime.now(launch_dt.tzinfo) - launch_dt).total_seconds()
                                
                                # Only process very new tokens (less than 1 minute for instant sniping)
                                if age_seconds < 60 and self._token_callback:
                                    logger.info(f"New token detected: {token.get('symbol')} ({token_address})")
                                    await self._token_callback(token)
                                    last_seen_addresses.add(token_address)
                            except Exception as e:
                                logger.debug(f"Error processing token timestamp: {e}")
                
                # Keep only recent addresses (last 100)
                if len(last_seen_addresses) > 100:
                    last_seen_addresses = set(list(last_seen_addresses)[-50:])
                
                # Poll every 2 seconds for faster detection (optimized for speed)
                await asyncio.sleep(2)
                
            except Exception as e:
                logger.error(f"Error in token polling: {e}")
                await asyncio.sleep(2)  # Faster retry
    
    async def _monitor_websocket(self):
        """Monitor Solana WebSocket for new token creation events."""
        # This would monitor Solana program logs for Pump.fun program
        # For now, we rely on polling
        while self._running:
            try:
                # Placeholder for WebSocket subscription
                # In production, subscribe to Pump.fun program logs
                await asyncio.sleep(30)
            except Exception as e:
                logger.debug(f"WebSocket monitoring error: {e}")
                await asyncio.sleep(30)
