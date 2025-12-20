FROM python:3.9.6-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies directly (avoid copying requirements.txt)
RUN pip install --no-cache-dir \
    pandas==2.2.2 \
    numpy==1.26.4 \
    psycopg2-binary==2.9.9 \
    python-dotenv==1.0.1 \
    scikit-learn==1.3.2

# Create directory structure
RUN mkdir -p /app/database /app/models

# Copy models directory
COPY . /app/models/

# Set Python path
ENV PYTHONPATH=/app

# Default command: train the model
CMD ["python", "-m", "models.predictor"]
