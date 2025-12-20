FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Copy requirements and install dependencies
# Build context must be from backend/ directory
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy daily scripts
COPY daily/sportsbook.py /app/sportsbook.py
COPY daily/teams_c.py /app/teams_c.py

# Create data directory
RUN mkdir -p /app/data

# Set working directory to where scripts are
WORKDIR /app

# Clean existing CSVs and run scripts
CMD sh -c "echo 'Cleaning existing CSV files...' && rm -f data/*.csv 2>/dev/null && echo 'Running sportsbook.py...' && python3 sportsbook.py && echo 'Running teams_c.py...' && python3 teams_c.py && echo 'Done! CSV files saved to data/ directory'"

