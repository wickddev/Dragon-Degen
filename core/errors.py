"""Custom exceptions for the trading bot."""


class TradingBotError(Exception):
    """Base exception for all trading bot errors."""
    pass


class ConfigurationError(TradingBotError):
    """Raised when configuration is invalid or missing."""
    pass


class WalletError(TradingBotError):
    """Raised when wallet operations fail."""
    pass


class TradingError(TradingBotError):
    """Raised when trading operations fail."""
    pass


class RiskLimitError(TradingBotError):
    """Raised when risk limits are exceeded."""
    pass


class ScannerError(TradingBotError):
    """Raised when scanner operations fail."""
    pass


class TelegramError(TradingBotError):
    """Raised when Telegram operations fail."""
    pass


class StorageError(TradingBotError):
    """Raised when storage operations fail."""
    pass

