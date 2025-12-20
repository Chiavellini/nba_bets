FROM python:3.9.6-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
RUN pip install --no-cache-dir \
    pandas==2.2.2 \
    psycopg2-binary==2.9.9 \
    python-dotenv==1.0.1 \
    aiohttp==3.10.11 \
    requests==2.32.3

# Copy database scripts
COPY scripts/ /app/scripts/
COPY data_sources/ /app/data_sources/
COPY data/ /app/data/

# Set working directory
WORKDIR /app

# Wait for postgres and run data loader
CMD ["python", "scripts/load_data.py"]
