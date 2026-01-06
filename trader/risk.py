"""Risk management and limits."""
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

from core.errors import RiskLimitError
from core.storage import Storage


logger = logging.getLogger("degen_sniper.trader.risk")


class RiskManager:
    """Manages trading risk and limits."""
    
    def __init__(
        self,
        storage: Storage,
        daily_limit: int = 10,
        max_positions: int = 3,
        position_size_sol: float = 0.1,
        max_position_size_sol: float = 0.5,
        take_profit_percent: float = 5.0,
        stop_loss_percent: float = -10.0,
        cooldown_seconds: int = 60
    ):
        """
        Initialize risk manager.
        
        Args:
            storage: Storage instance
            daily_limit: Maximum trades per day
            max_positions: Maximum open positions
            position_size_sol: Default position size in SOL
            max_position_size_sol: Maximum position size in SOL
            take_profit_percent: Take profit percentage
            stop_loss_percent: Stop loss percentage
            cooldown_seconds: Cooldown between trades
        """
        self.storage = storage
        self.daily_limit = daily_limit
        self.max_positions = max_positions
        self.position_size_sol = position_size_sol
        self.max_position_size_sol = max_position_size_sol
        self.take_profit_percent = take_profit_percent
        self.stop_loss_percent = stop_loss_percent
        self.cooldown_seconds = cooldown_seconds
        self._last_trade_time: Optional[datetime] = None
    
    def can_trade(self) -> tuple[bool, Optional[str]]:
        """
        Check if trading is allowed.
        
        Returns:
            Tuple of (can_trade: bool, reason: Optional[str])
        """
        # Check daily limit
        today_trades = self.storage.get_today_trade_count()
        if today_trades >= self.daily_limit:
            return False, f"Daily limit reached: {today_trades}/{self.daily_limit}"
        
        # Check open positions
        open_positions = self.storage.get_open_positions()
        if len(open_positions) >= self.max_positions:
            return False, f"Max positions reached: {len(open_positions)}/{self.max_positions}"
        
        # Check cooldown
        if self._last_trade_time:
            elapsed = (datetime.now() - self._last_trade_time).total_seconds()
            if elapsed < self.cooldown_seconds:
                remaining = self.cooldown_seconds - elapsed
                return False, f"Cooldown active: {remaining:.0f}s remaining"
        
        return True, None
    
    def record_trade(self):
        """Record that a trade was executed."""
        self._last_trade_time = datetime.now()
    
    def get_position_size(self, available_balance: float) -> float:
        """
        Calculate position size.
        
        Args:
            available_balance: Available SOL balance
        
        Returns:
            Position size in SOL
        """
        # Use configured position size, but don't exceed available balance or max
        size = min(
            self.position_size_sol,
            available_balance * 0.9,  # Leave 10% buffer
            self.max_position_size_sol
        )
        return max(0.01, size)  # Minimum 0.01 SOL
    
    def should_take_profit(self, entry_price: float, current_price: float) -> bool:
        """
        Check if take profit should be triggered.
        
        Args:
            entry_price: Entry price
            current_price: Current price
        
        Returns:
            True if take profit should be triggered
        """
        if entry_price <= 0:
            return False
        
        profit_percent = ((current_price - entry_price) / entry_price) * 100
        return profit_percent >= self.take_profit_percent
    
    def should_stop_loss(self, entry_price: float, current_price: float) -> bool:
        """
        Check if stop loss should be triggered.
        
        Args:
            entry_price: Entry price
            current_price: Current price
        
        Returns:
            True if stop loss should be triggered
        """
        if entry_price <= 0:
            return False
        
        loss_percent = ((current_price - entry_price) / entry_price) * 100
        return loss_percent <= self.stop_loss_percent
    
    def get_exit_reason(
        self,
        entry_price: float,
        current_price: float
    ) -> Optional[str]:
        """
        Get reason for exit if conditions are met.
        
        Args:
            entry_price: Entry price
            current_price: Current price
        
        Returns:
            Exit reason or None
        """
        if self.should_take_profit(entry_price, current_price):
            return "take_profit"
        if self.should_stop_loss(entry_price, current_price):
            return "stop_loss"
        return None

