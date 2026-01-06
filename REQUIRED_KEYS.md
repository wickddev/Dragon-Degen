# Required API Keys and Configuration Values

## What You Need to Provide

### 1. Solana Wallet Private Key
- **What**: Your Solana wallet's private key (Base58 encoded)
- **How to get**: 
  - Export from Phantom/Solflare wallet
  - Settings → Security → Export Private Key
- **Format**: Long string of letters/numbers (Base58)
- **Example**: `5KQwrP...your_key_here`

### 2. Helius.dev API Key (Recommended for Speed)
- **What**: API key from Helius.dev for fast RPC endpoints
- **How to get**:
  1. Go to https://www.helius.dev/
  2. Sign up for free account
  3. Create API key
  4. Copy the key
- **Format**: String (alphanumeric)
- **Example**: `abc123-def456-ghi789`
- **Why**: Much faster than public RPCs (5-10x speed improvement)

### 3. Telegram Bot Token
- **What**: Token for your Telegram bot
- **How to get**:
  1. Open Telegram
  2. Search for `@BotFather`
  3. Send `/newbot`
  4. Follow instructions
  5. Copy the token
- **Format**: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`
- **Example**: `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz123456`

### 4. Telegram Chat ID
- **What**: Your Telegram user/chat ID
- **How to get**:
  1. Open Telegram
  2. Search for `@userinfobot`
  3. Start chat
  4. It will show your Chat ID (a number)
- **Format**: Number
- **Example**: `123456789`

## Optional Configuration (Can Use Defaults)

### Risk Management Settings
- `DAILY_TRADE_LIMIT`: Max trades per day (default: 10)
- `MAX_POSITIONS`: Max open positions (default: 3)
- `POSITION_SIZE_SOL`: Position size in SOL (default: 0.1)
- `TAKE_PROFIT_PERCENT`: Take profit % (default: 5.0)
- `STOP_LOSS_PERCENT`: Stop loss % (default: -10.0)
- `COOLDOWN_SECONDS`: Cooldown between trades (default: 60)

### Scanner Settings
- `MIN_LIQUIDITY`: Minimum liquidity in SOL (default: 1.0)
- `MAX_TOKEN_AGE_SECONDS`: Max token age in seconds (default: 60)

## Summary - 4 Required Values

1. ✅ **PRIVATE_KEY** - Your Solana wallet private key
2. ✅ **HELIUS_API_KEY** - Helius.dev API key (or use public RPC)
3. ✅ **TELEGRAM_TOKEN** - Telegram bot token from @BotFather
4. ✅ **TELEGRAM_CHAT_ID** - Your Telegram chat ID from @userinfobot

Once you have these 4 values, I'll hardcode them into the project!

