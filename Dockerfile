# Use Python 3.11 slim image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy ALL application code (ensures package structure is preserved)
COPY . .

# Verify package structure exists (fail build if packages are missing)
RUN test -d /app/core && \
    test -f /app/core/__init__.py && \
    test -d /app/telegram && \
    test -f /app/telegram/__init__.py && \
    test -d /app/scanner && \
    test -f /app/scanner/__init__.py && \
    test -d /app/trader && \
    test -f /app/trader/__init__.py && \
    test -f /app/main.py && \
    test -f /app/config.py && \
    echo "✅ All packages and files verified" || \
    (echo "❌ Package structure verification failed!" && \
     echo "Contents of /app:" && ls -la /app && \
     echo "Contents of /app/core:" && ls -la /app/core 2>/dev/null || echo "core/ does not exist!" && \
     exit 1)

# Test that Python can import core module
RUN python -c "import sys; sys.path.insert(0, '/app'); import core; import core.errors; print('✅ Core module imports successfully')" || \
    (echo "❌ Core module import test failed!" && \
     python -c "import sys; print('Python path:', sys.path)" && \
     exit 1)

# Create logs directory
RUN mkdir -p logs

# Set Python to unbuffered mode for better logging
ENV PYTHONUNBUFFERED=1

# Set PYTHONPATH to include current directory (redundant but ensures it works)
ENV PYTHONPATH=/app

# Run the bot
CMD ["python", "main.py"]
