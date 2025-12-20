FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Copy requirements and install Python deps
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Create data directory
RUN mkdir -p /app/backend/daily/data

# Copy daily scripts
COPY backend/daily/sportsbook.py backend/daily/teams_c.py /app/backend/daily/

# Set working directory to daily
WORKDIR /app/backend/daily

# Run daily pipeline
CMD ["sh", "-c", "python teams_c.py && python sportsbook.py"]

