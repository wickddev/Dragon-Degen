# Railway Deployment Guide

## Quick Deploy

1. **Install Railway CLI** (if not already installed):
   ```bash
   npm i -g @railway/cli
   ```

2. **Login to Railway**:
   ```bash
   railway login
   ```

3. **Initialize project**:
   ```bash
   railway init
   ```

4. **Deploy**:
   ```bash
   railway up
   ```

## Deployment Methods

### Method 1: Using Dockerfile (Recommended)

The project includes a `Dockerfile` which Railway will automatically detect and use.

**Advantages:**
- ✅ More reliable
- ✅ Better control over environment
- ✅ Faster builds with caching

### Method 2: Using Railway's Auto-Detection

If you prefer not to use Dockerfile:

1. Delete or rename `Dockerfile`
2. Railway will auto-detect Python from `requirements.txt`
3. Use `runtime.txt` with format: `3.11` (not `python-3.11.0`)

## Troubleshooting

### Error: "mise install failed"

**Solution**: Use Dockerfile method (already included)

The `Dockerfile` bypasses Railway's mise system and uses Docker directly.

### Error: "Python version not found"

**Solution**: Update `runtime.txt` to just `3.11` (already fixed)

### Error: "Module not found"

**Solution**: Make sure all dependencies are in `requirements.txt`

### Error: "Build timeout"

**Solution**: 
- Check `requirements.txt` for heavy dependencies
- Consider using `--no-cache-dir` in Dockerfile (already added)

## Environment Variables

Since we're using hardcoded config, **no environment variables needed** in Railway!

All configuration is in `config.py`.

## Monitoring

After deployment:

1. Check logs: `railway logs`
2. Check status: `railway status`
3. View in dashboard: `railway open`

## Files for Railway

✅ **Included:**
- `Dockerfile` - For reliable builds
- `Procfile` - Process definition
- `requirements.txt` - Python dependencies
- `railway.json` - Railway configuration (optional)

❌ **Ignored** (via `.railwayignore`):
- Development files
- Logs
- Database files
- Config documentation

## Quick Commands

```bash
# Deploy
railway up

# View logs
railway logs

# Open dashboard
railway open

# Check status
railway status
```

## Notes

- The bot will start automatically after deployment
- Send `/start` in Telegram to begin trading
- All configuration is hardcoded in `config.py` (no env vars needed)

