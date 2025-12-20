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

# Copy requirements file (from backend/ directory)
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Create directory structure that matches backend/daily/
# Scripts will save CSVs directly in the daily/data/ directory
RUN mkdir -p /app/backend/daily/data

# Copy daily scripts to backend/daily/
COPY daily/sportsbook.py daily/teams_c.py /app/backend/daily/

# Set working directory to match script location
WORKDIR /app/backend/daily

# Run the daily scripts with cleanup of old CSVs
# First clean existing CSVs, then run both scripts
CMD sh -c "echo 'Cleaning existing CSV files...' && rm -f data/*.csv 2>/dev/null && echo 'Running sportsbook.py...' && python3 sportsbook.py && echo 'Running teams_c.py...' && python3 teams_c.py && echo 'Done! CSV files saved to data/ directory'"

