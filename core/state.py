"""Bot state management."""
from enum import Enum
from typing import Optional
from datetime import datetime

from core.storage import Storage


class BotState(Enum):
    """Bot operational states."""
    STOPPED = "stopped"
    PAUSED = "paused"
    RUNNING = "running"


class StateManager:
    """Manages bot state and operational flags."""
    
    def __init__(self, storage: Storage):
        """
        Initialize state manager.
        
        Args:
            storage: Storage instance for persistence
        """
        self.storage = storage
        self._state = BotState.STOPPED
        self._load_state()
    
    def _load_state(self):
        """Load state from storage."""
        state_str = self.storage.get_state("bot_state")
        if state_str:
            try:
                self._state = BotState(state_str)
            except ValueError:
                self._state = BotState.STOPPED
    
    @property
    def state(self) -> BotState:
        """Get current bot state."""
        return self._state
    
    def set_state(self, new_state: BotState):
        """Set bot state and persist."""
        self._state = new_state
        self.storage.set_state("bot_state", new_state.value)
    
    def is_running(self) -> bool:
        """Check if bot is running."""
        return self._state == BotState.RUNNING
    
    def is_paused(self) -> bool:
        """Check if bot is paused."""
        return self._state == BotState.PAUSED
    
    def is_stopped(self) -> bool:
        """Check if bot is stopped."""
        return self._state == BotState.STOPPED
    
    def start(self):
        """Start the bot."""
        self.set_state(BotState.RUNNING)
    
    def pause(self):
        """Pause the bot."""
        self.set_state(BotState.PAUSED)
    
    def resume(self):
        """Resume the bot."""
        self.set_state(BotState.RUNNING)
    
    def stop(self):
        """Stop the bot."""
        self.set_state(BotState.STOPPED)

