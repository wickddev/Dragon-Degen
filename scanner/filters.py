"""Token filtering logic."""
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger("degen_sniper.scanner.filters")


class TokenFilter:
    """Filters tokens based on trading criteria."""
    
    def __init__(
        self,
        min_liquidity: float = 1.0,  # Default: 1 SOL minimum
        max_liquidity: float = float('inf'),
        min_market_cap: float = 0.0,
        max_market_cap: float = float('inf'),
        max_age_seconds: int = 60  # Default: 1 minute (faster sniping)
    ):
        """
        Initialize token filter.
        
        Args:
            min_liquidity: Minimum liquidity in SOL
            max_liquidity: Maximum liquidity in SOL
            min_market_cap: Minimum market cap in SOL
            max_market_cap: Maximum market cap in SOL
            max_age_seconds: Maximum token age in seconds
        """
        self.min_liquidity = min_liquidity
        self.max_liquidity = max_liquidity
        self.min_market_cap = min_market_cap
        self.max_market_cap = max_market_cap
        self.max_age_seconds = max_age_seconds
    
    def should_trade(self, token_data: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """
        Determine if a token should be traded.
        
        Args:
            token_data: Token information dictionary
        
        Returns:
            Tuple of (should_trade: bool, reason: Optional[str])
        """
        # Check liquidity
        liquidity = token_data.get("liquidity", 0.0)
        if liquidity < self.min_liquidity:
            return False, f"Liquidity too low: {liquidity:.2f} < {self.min_liquidity:.2f}"
        
        if liquidity > self.max_liquidity:
            return False, f"Liquidity too high: {liquidity:.2f} > {self.max_liquidity:.2f}"
        
        # Check market cap
        market_cap = token_data.get("market_cap", 0.0)
        if market_cap < self.min_market_cap:
            return False, f"Market cap too low: {market_cap:.2f} < {self.min_market_cap:.2f}"
        
        if market_cap > self.max_market_cap:
            return False, f"Market cap too high: {market_cap:.2f} > {self.max_market_cap:.2f}"
        
        # Check token age
        launch_time = token_data.get("launch_time")
        if launch_time:
            from datetime import datetime
            try:
                if isinstance(launch_time, str):
                    launch_dt = datetime.fromisoformat(launch_time.replace('Z', '+00:00'))
                else:
                    launch_dt = launch_time
                
                age_seconds = (datetime.now(launch_dt.tzinfo) - launch_dt).total_seconds()
                if age_seconds > self.max_age_seconds:
                    return False, f"Token too old: {age_seconds:.0f}s > {self.max_age_seconds}s"
            except Exception as e:
                logger.warning(f"Error parsing launch time: {e}")
        
        # All checks passed
        return True, None
    
    def filter_token(self, token_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Filter a token and return it if it passes, None otherwise.
        
        Args:
            token_data: Token information dictionary
        
        Returns:
            Token data if it passes filters, None otherwise
        """
        should_trade, reason = self.should_trade(token_data)
        
        if should_trade:
            logger.info(f"Token passed filters: {token_data.get('symbol', 'N/A')} ({token_data.get('address', 'N/A')})")
            return token_data
        else:
            logger.debug(f"Token filtered out: {reason}")
            return None

