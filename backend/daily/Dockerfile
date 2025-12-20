# Use Python 3.9.6 slim image
FROM python:3.9.6-slim

# Set working directory
WORKDIR /app

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies directly
RUN pip install --no-cache-dir \
    requests==2.32.3 \
    aiohttp==3.10.11 \
    pandas==2.2.2 \
    numpy==1.26.4 \
    scikit-learn==1.3.2 \
    python-dotenv==1.0.1

# Create directory structure
RUN mkdir -p /app/backend/daily/data /app/backend/odds /app/backend/models

# Copy daily scripts
COPY sportsbook.py teams_c.py predict_daily_games.py /app/backend/daily/

# Set working directory
WORKDIR /app/backend/daily

# Default: just run predictions (CSVs should already exist)
CMD ["python3", "predict_daily_games.py"]

