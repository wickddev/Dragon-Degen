"""Configuration management - HARDCODED VALUES."""
# ⚠️ IMPORTANT: Replace the placeholder values below with your actual keys!

from core.errors import ConfigurationError


class Config:
    """Manages bot configuration with hardcoded values."""
    
    # ============================================
    # REQUIRED - REPLACE THESE WITH YOUR VALUES
    # ============================================
    
    # Your Solana wallet private key (Base58 encoded)
    # ⚠️ DO NOT SHARE THIS WITH ANYONE
    PRIVATE_KEY = "3Amc9bRhU6yWsaGWjYyqBHLKH6bM3buqXP6SqVi9Ws6eWSyVJgSBMV1KVmtJZvudZSn69kG2AShaiCf4dyqdoTMR"
    
    # Helius.dev API key for faster and more efficient Solana RPC access
    HELIUS_API_KEY = "deec6306-29eb-46bd-9aea-4ec2c9d4ea32"
    
    # Telegram Bot Token from BotFather
    TELEGRAM_TOKEN = "8239088682:AAHjaKksLiCidHZ7nig_nv6UcJsW4XaL4no"
    
    # Telegram Chat ID to receive notifications
    TELEGRAM_CHAT_ID = "8461935419"
    
    # ============================================
    # RPC ENDPOINTS (Auto-configured)
    # ============================================
    
    @classmethod
    def _get_rpc_urls(cls):
        """Get RPC URLs based on Helius API key."""
        if cls.HELIUS_API_KEY and cls.HELIUS_API_KEY != "YOUR_HELIUS_API_KEY_HERE":
            # Use Helius (faster)
            base_url = f"https://mainnet.helius-rpc.com/?api-key={cls.HELIUS_API_KEY}"
            wss_url = f"wss://mainnet.helius-rpc.com/?api-key={cls.HELIUS_API_KEY}"
        else:
            # Use public RPC (slower, rate-limited)
            base_url = "https://api.mainnet-beta.solana.com"
            wss_url = "wss://api.mainnet-beta.solana.com"
        return base_url, wss_url
    
    @classmethod
    def get_rpc_http_url(cls) -> str:
        """Get HTTP RPC URL."""
        return cls._get_rpc_urls()[0]
    
    @classmethod
    def get_rpc_wss_url(cls) -> str:
        """Get WebSocket RPC URL."""
        return cls._get_rpc_urls()[1]
    
    # ============================================
    # OPTIONAL - RISK MANAGEMENT (Can adjust)
    # ============================================
    
    DAILY_TRADE_LIMIT: int = 10
    MAX_POSITIONS: int = 3
    POSITION_SIZE_SOL: float = 0.1
    MAX_POSITION_SIZE_SOL: float = 0.5
    TAKE_PROFIT_PERCENT: float = 5.0
    STOP_LOSS_PERCENT: float = -10.0
    COOLDOWN_SECONDS: int = 60
    
    # ============================================
    # OPTIONAL - SCANNER SETTINGS (Can adjust)
    # ============================================
    
    MIN_LIQUIDITY: float = 1.0  # Minimum 1 SOL liquidity
    MAX_LIQUIDITY: float = float('inf')
    MIN_MARKET_CAP: float = 0.0
    MAX_MARKET_CAP: float = float('inf')
    MAX_TOKEN_AGE_SECONDS: int = 60  # 1 minute (fast sniping)
    
    # ============================================
    # LOGGING
    # ============================================
    
    LOG_LEVEL: str = "INFO"
    
    @classmethod
    def load(cls):
        """Validate configuration."""
        # Check required values
        required = {
            "PRIVATE_KEY": cls.PRIVATE_KEY,
            "TELEGRAM_TOKEN": cls.TELEGRAM_TOKEN,
            "TELEGRAM_CHAT_ID": cls.TELEGRAM_CHAT_ID
        }
        
        for name, value in required.items():
            if not value or value.startswith("YOUR_") or value.endswith("_HERE"):
                raise ConfigurationError(
                    f"Missing required configuration: {name}\n"
                    f"Please edit config.py and set {name} with your actual value."
                )
        
        # Validate Telegram Chat ID is numeric
        try:
            int(cls.TELEGRAM_CHAT_ID)
        except (ValueError, TypeError):
            raise ConfigurationError(
                f"TELEGRAM_CHAT_ID must be a number. Got: {cls.TELEGRAM_CHAT_ID}"
            )
        
        # Warn if using public RPC
        if not cls.HELIUS_API_KEY or cls.HELIUS_API_KEY == "YOUR_HELIUS_API_KEY_HERE":
            print("⚠️  WARNING: Using public RPC (slower). Consider getting Helius.dev API key for faster sniping.")
    
    @classmethod
    def get_risk_config(cls) -> dict:
        """Get risk management configuration."""
        return {
            "daily_limit": cls.DAILY_TRADE_LIMIT,
            "max_positions": cls.MAX_POSITIONS,
            "position_size_sol": cls.POSITION_SIZE_SOL,
            "max_position_size_sol": cls.MAX_POSITION_SIZE_SOL,
            "take_profit_percent": cls.TAKE_PROFIT_PERCENT,
            "stop_loss_percent": cls.STOP_LOSS_PERCENT,
            "cooldown_seconds": cls.COOLDOWN_SECONDS
        }
    
    @classmethod
    def get_filter_config(cls) -> dict:
        """Get token filter configuration."""
        return {
            "min_liquidity": cls.MIN_LIQUIDITY,
            "max_liquidity": cls.MAX_LIQUIDITY,
            "min_market_cap": cls.MIN_MARKET_CAP,
            "max_market_cap": cls.MAX_MARKET_CAP,
            "max_age_seconds": cls.MAX_TOKEN_AGE_SECONDS
        }
