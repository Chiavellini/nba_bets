# NBA Bets Backend

This directory contains the backend components for the NBA Bets project.

## Project Structure

```
backend/
├── database/                   # PostgreSQL database setup and management
│   ├── setup.py               # Main database setup script (run this first!)
│   ├── connection.py          # Database connection utilities
│   ├── docker-compose.yml     # Docker configuration for PostgreSQL
│   ├── schema.sql             # Database schema definition
│   ├── scripts/               # Data loading and maintenance scripts
│   │   ├── load_data.py       # Load game data into database
│   │   ├── load_team_seasons.py  # Load team season stats
│   │   ├── reload_data.py     # Reload all data (useful for updates)
│   │   └── verify_data.py     # Check data quality
│   ├── data_sources/          # Scripts to fetch data from NBA API
│   │   ├── fetch_games.py     # Fetch historical game data
│   │   └── fetch_team_seasons.py  # Generate team season stats
│   ├── data/                  # CSV data files
│   │   ├── kg_22-14_with_rest.csv  # Historical game data
│   │   └── all_seasons.csv    # Team season stats (generated)
│   └── docs/                  # Database documentation
│       ├── README.md          # Database setup guide
│       ├── TEAM_SEASON_STATS.md  # Team season stats documentation
│       └── SECURITY.md        # Security best practices
│
├── daily/                     # Daily betting operations (not modified)
│   ├── getters/               # Daily data fetchers
│   └── data/                  # Daily CSV outputs
│
├── .env                       # Environment variables (DO NOT COMMIT)
├── .env.example              # Example environment configuration
├── requirements.txt          # Python dependencies
└── verify_env.py             # Validate environment setup
```

## Quick Start

### 1. Install Dependencies

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy the example env file
cp .env.example .env

# Edit .env and set your database password
# DB_PASSWORD=your_secure_password
```

### 3. Setup Database

```bash
# Run the automated setup (this will do everything!)
python database/setup.py
```

This will:
- Start PostgreSQL in Docker
- Generate team season stats from NBA API
- Load all historical data
- Clean incomplete records
- Verify the database

### 4. Connect with TablePlus

Use these credentials in TablePlus:
- **Host**: localhost
- **Port**: 5432
- **Database**: sports_odds
- **User**: postgres
- **Password**: (from your .env file)

## Database Information

The database contains 4 tables:
- **teams**: NBA team information (30 teams)
- **games**: Historical game data (2014-2022)
- **game_stats**: Per-team game statistics
- **team_season_stats**: Aggregated season stats (2014-2025)

For detailed database documentation, see [database/docs/README.md](database/docs/README.md)

## Common Tasks

### Remontar la BD desde 0 (One-liner)
```bash
# Desde /backend
docker rm -f sports_odds_db; cd database && docker-compose down -v && cd .. && python database/setup.py
```

Este comando:
1. Elimina el contenedor si existe
2. Borra el volumen de datos (limpieza completa)
3. Ejecuta el setup completo desde cero

### Regenerate Team Season Stats
```bash
cd database/data_sources
python fetch_team_seasons.py
```

### Reload All Data (sin borrar el contenedor)
```bash
cd database/scripts
python reload_data.py
```

### Verify Data Quality
```bash
cd database/scripts
python verify_data.py
```

### Stop Database
```bash
cd database
docker-compose down
```

### Stop Database y Borrar Datos
```bash
cd database
docker-compose down -v  # La bandera -v elimina el volumen
```

### Start Database (after initial setup)
```bash
cd database
docker-compose up -d
```

## Environment Variables

All configuration is managed through `.env`:

```bash
# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=sports_odds
DB_USER=postgres
DB_PASSWORD=your_password

# Docker Postgres Configuration
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password
POSTGRES_DB=sports_odds

# CSV Data Paths
CSV_PATH=./database/data/kg_22-14_with_rest.csv
ALL_SEASONS_CSV_PATH=./database/data/all_seasons.csv
```

## Security Notes

- **Never commit `.env`** - it contains sensitive credentials
- Use strong passwords for database access
- See [database/docs/SECURITY.md](database/docs/SECURITY.md) for best practices

## Troubleshooting

### Port 5432 already in use
Another PostgreSQL instance is running. Either:
- Stop the other instance
- Change `DB_PORT` in `.env` to another port (e.g., 5433)

### Docker not running
Make sure Docker Desktop is running before executing `database/setup.py`

### CSV generation timeout
If NBA API is slow, you can manually generate:
```bash
cd database/data_sources
python fetch_team_seasons.py
```

## Development

This project uses:
- **PostgreSQL 16** for database
- **Docker** for containerization
- **Python 3.9+** for scripts
- **pandas** for data transformation
- **psycopg2** for database connection
- **aiohttp** for async NBA API calls
