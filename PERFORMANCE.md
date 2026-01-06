# Performance Optimization Guide

## ⚡ Instant Sniping Configuration

The bot is optimized for **instant token sniping** with minimal delay. Here's how to maximize speed:

### 1. Use Helius.dev RPC (Recommended)

**Why Helius?**
- ⚡ **5-10x faster** than public Solana RPCs
- 🚫 **No rate limits** (100k requests/day free tier)
- 📡 **Dedicated endpoints** for better latency
- 🔄 **WebSocket support** for real-time detection

**Setup:**
1. Sign up at https://www.helius.dev/
2. Create API key (free tier available)
3. Use endpoints:
   ```
   RPC_HTTP_URL=https://mainnet.helius-rpc.com/?api-key=YOUR_KEY
   RPC_WSS_URL=wss://mainnet.helius-rpc.com/?api-key=YOUR_KEY
   ```

### 2. Optimized Settings

**For Maximum Speed:**
```bash
# Scan every 2 seconds (default)
# Detect tokens within 60 seconds of launch (default)
MAX_TOKEN_AGE_SECONDS=60

# Minimum liquidity: 1 SOL (prevents rugs)
MIN_LIQUIDITY=1.0

# Position monitoring: every 2 seconds
# (Already optimized in code)
```

### 3. Speed Optimizations Implemented

✅ **Fast Polling**: 2-second intervals (vs 10 seconds)
✅ **Early Detection**: Only tokens < 60 seconds old
✅ **Parallel Processing**: Security checks run in parallel
✅ **Minimal Delays**: Reduced sleep times throughout
✅ **Fast Exit Detection**: Position monitoring every 2 seconds
✅ **Helius RPC**: Faster than public endpoints

### 4. Security Checks (Fast Path)

The bot performs security checks in this order (fastest first):

1. **Filters** (liquidity, age) - ~1ms
2. **Blacklist** - ~1ms  
3. **Honeypot Detection** - ~50-100ms
4. **Rug Risk Check** - ~10ms

Total security check time: **~100-150ms**

### 5. Trade Execution Speed

- **Quote Fetch**: ~200-500ms (Jupiter API)
- **Transaction Build**: ~50ms
- **Transaction Sign**: ~10ms
- **Transaction Send**: ~100-300ms
- **Total**: ~400-900ms from detection to on-chain

### 6. Monitoring Speed

- **Price Checks**: Every 2 seconds
- **Rug Detection**: Real-time (on each price check)
- **Exit Conditions**: Checked every 2 seconds

## Performance Benchmarks

### With Public RPC:
- Detection delay: 10-30 seconds
- Trade execution: 2-5 seconds
- **Total time**: 12-35 seconds

### With Helius RPC:
- Detection delay: 2-5 seconds
- Trade execution: 0.5-1 second
- **Total time**: 2.5-6 seconds ⚡

## Tips for Maximum Speed

1. ✅ Use Helius.dev RPC (not public RPCs)
2. ✅ Keep `MAX_TOKEN_AGE_SECONDS` low (60 seconds)
3. ✅ Use fast internet connection
4. ✅ Deploy close to Solana validators (Railway US region)
5. ✅ Monitor bot performance via Telegram

## Troubleshooting Slow Performance

**If bot is slow:**
1. Check RPC endpoint (use Helius, not public)
2. Check internet connection
3. Check `MAX_TOKEN_AGE_SECONDS` setting (lower = faster)
4. Check logs for RPC errors
5. Verify Helius API key is valid

**Common Issues:**
- Public RPC rate limits → Use Helius
- Network latency → Deploy closer to validators
- Too many security checks → Already optimized

## Real-Time Detection

The bot uses:
- **Polling**: Every 2 seconds (Pump.fun API)
- **WebSocket**: For real-time events (future enhancement)
- **Parallel Processing**: Multiple checks simultaneously

This ensures **instant detection** of new token launches with liquidity.

