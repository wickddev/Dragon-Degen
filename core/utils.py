"""Utility functions for the trading bot."""
import asyncio
from typing import Any, Callable, Coroutine
from functools import wraps


def retry_async(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,)
):
    """
    Decorator for retrying async functions.
    
    Args:
        max_attempts: Maximum number of retry attempts
        delay: Initial delay between retries in seconds
        backoff: Multiplier for delay after each retry
        exceptions: Tuple of exceptions to catch and retry on
    """
    def decorator(func: Callable[..., Coroutine]) -> Callable[..., Coroutine]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            current_delay = delay
            last_exception = None
            
            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        await asyncio.sleep(current_delay)
                        current_delay *= backoff
                    else:
                        raise
            
            if last_exception:
                raise last_exception
        
        return wrapper
    return decorator


def format_sol(amount: float) -> str:
    """Format SOL amount for display."""
    return f"{amount:.6f} SOL"


def format_percent(value: float) -> str:
    """Format percentage for display."""
    sign = "+" if value >= 0 else ""
    return f"{sign}{value:.2f}%"


def truncate_address(address: str, start: int = 6, end: int = 4) -> str:
    """Truncate address for display."""
    if len(address) <= start + end:
        return address
    return f"{address[:start]}...{address[-end:]}"

