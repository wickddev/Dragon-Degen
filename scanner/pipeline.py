"""Token scanning pipeline."""
import asyncio
import logging
from typing import Optional, Callable, Dict, Any

from scanner.source_pumpfun import PumpFunScanner
from scanner.filters import TokenFilter
from core.errors import ScannerError


logger = logging.getLogger("degen_sniper.scanner.pipeline")


class ScannerPipeline:
    """Orchestrates token scanning and filtering."""
    
    def __init__(
        self,
        rpc_wss_url: str,
        rpc_http_url: str,
        token_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
        filter_config: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize scanner pipeline.
        
        Args:
            rpc_wss_url: WebSocket RPC URL
            rpc_http_url: HTTP RPC URL for security checks
            token_callback: Callback when token passes filters
            filter_config: Configuration for token filters
        """
        self.scanner = PumpFunScanner(rpc_wss_url)
        self.filter = TokenFilter(**(filter_config or {}))
        self.security = SecurityChecker(rpc_http_url)
        self._token_callback = token_callback
        self._running = False
    
    def set_token_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """Set callback for filtered tokens."""
        self._token_callback = callback
    
    async def _on_token_detected(self, token_data: Dict[str, Any]):
        """Handle token detection from scanner - optimized for speed."""
        try:
            # Fast path: Apply filters first (fastest check)
            filtered_token = self.filter.filter_token(token_data)
            if not filtered_token:
                return  # Rejected by filters, skip security checks
            
            # Security checks (honeypot, blacklist, rug detection)
            is_safe, security_reason = await self.security.check_token_security(filtered_token)
            if not is_safe:
                logger.warning(f"Token rejected by security: {security_reason}")
                return
            
            # All checks passed - trigger callback immediately
            if self._token_callback:
                logger.info(f"✅ Token approved for sniping: {filtered_token.get('symbol', 'N/A')} ({filtered_token.get('address', 'N/A')})")
                await self._token_callback(filtered_token)
        except Exception as e:
            logger.error(f"Error processing token: {e}", exc_info=True)
    
    async def start(self):
        """Start the scanning pipeline."""
        if self._running:
            logger.warning("Scanner pipeline already running")
            return
        
        self._running = True
        await self.security.start()
        self.scanner.set_token_callback(self._on_token_detected)
        await self.scanner.start()
        logger.info("Scanner pipeline started (optimized for instant sniping)")
    
    async def stop(self):
        """Stop the scanning pipeline."""
        self._running = False
        await self.scanner.stop()
        await self.security.stop()
        logger.info("Scanner pipeline stopped")
    
    def is_running(self) -> bool:
        """Check if pipeline is running."""
        return self._running

