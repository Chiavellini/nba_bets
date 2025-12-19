# NBA Bets

NBA betting analysis project with historical game data and PostgreSQL database integration.

## Project Structure

```
nba_bets/
├── backend/
│   ├── daily/              # Daily data fetching scripts
│   │   └── getters/        # Current games and teams data
│   ├── setup/              # Initial setup and database
│   │   ├── getters/        # Historical data fetchers
│   │   └── sports_odds_db/ # PostgreSQL database setup
│   ├── db_connection.py    # Database connection module
│   ├── db_setup.py         # Automated database setup script
│   ├── requirements.txt    # Python dependencies
│   ├── .env                # Environment configuration (local)
│   └── .env.example        # Environment template
└── README.md
```

## Database Schema

The project uses a normalized PostgreSQL database with four main tables:

- **teams** (30 NBA teams with conference/division info)
- **games** (~26k historical games from 2003-2022)
- **game_stats** (~53k rows, 2 per game with individual game team statistics)
- **team_season_stats** (330 rows, aggregated stats by team per season from 2014-2025)

See [backend/setup/sports_odds_db/README.md](backend/setup/sports_odds_db/README.md) for detailed schema information.

## Setup Instructions

### Prerequisites

1. **Python 3.9+**
2. **Docker & Docker Compose** - [Install Docker](https://docs.docker.com/get-docker/)
3. **Git** (already installed if you cloned this repo)

### Installation

1. **Clone the repository** (if you haven't already):
   ```bash
   git clone <your-repo-url>
   cd nba_bets
   ```

2. **Set up Python virtual environment**:
   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**:
   ```bash
   # The .env file is already created with default values
   # Edit backend/.env if you need to customize database settings
   ```

5. **Set up the database**:
   ```bash
   # Run the automated setup script
   python db_setup.py
   ```

   This script will:
   - Check for Docker and Docker Compose
   - Verify environment variables are configured
   - Start the PostgreSQL container
   - Install required dependencies (pandas, psycopg2-binary, aiohttp)
   - **Generate team season stats by fetching from NBA API** (using teams_h.py)
   - Create the database schema (4 tables)
   - Load ~26k historical games into the database
   - Load 330 team season records (if CSV generation succeeded)
   - Verify the setup

   **Note:** The team season stats generation fetches data from the NBA API and may take 5-10 minutes. If it fails or times out, the database will still be set up with the other tables, and you can generate it manually later.

### Manual Database Setup (Alternative)

If you prefer to set up manually:

```bash
# 1. Start the database
cd setup/sports_odds_db
docker-compose up -d

# 2. Wait for database to be ready (~5 seconds)

# 3. Generate team season stats (optional, takes 5-10 minutes)
cd ../getters
python teams_h.py
cd ../sports_odds_db

# 4. Load the data
python load_data.py

# 5. Verify
docker-compose exec postgres psql -U $POSTGRES_USER -d $POSTGRES_DB -c "SELECT COUNT(*) FROM games;"
```

### Generating Team Season Stats Later

If the automated setup skipped team season stats generation, you can run it manually:

```bash
# 1. Generate the CSV (fetches from NBA API, takes 5-10 minutes)
cd backend/setup/getters
python teams_h.py

# 2. Reload the database to include the new data
cd ../..
python reload_data.py
```

## Usage

### Testing the Database Connection

```bash
cd backend
python db_connection.py
```

This will test the connection and display sample data.

### Using the Database in Your Code

```python
from db_connection import (
    get_db_cursor, get_all_teams, get_games_by_team,
    get_team_season_stats, get_season_leaders, get_team_rest_analysis
)

# Get all teams
teams = get_all_teams()
print(f"Found {len(teams)} teams")

# Get recent games for a specific team
lakers_games = get_games_by_team(1610612747, limit=5)

# Get Lakers season stats for 2023-24
lakers_stats = get_team_season_stats(1610612747, '2023-24')
print(f"Lakers 2023-24: {lakers_stats['w']}-{lakers_stats['l']}, {lakers_stats['pts_avg']} PPG")

# Get top scoring teams in 2023-24
top_scorers = get_season_leaders('2023-24', 'pts_avg', limit=5)
for team in top_scorers:
    print(f"{team['abbreviation']}: {team['pts_avg']} PPG")

# Analyze rest day impact for Lakers
rest_analysis = get_team_rest_analysis(1610612747, '2023-24')
print(f"0 days rest: {rest_analysis['rest_0_w']}-{rest_analysis['rest_0_l']}")
print(f"1 day rest: {rest_analysis['rest_1_w']}-{rest_analysis['rest_1_l']}")

# Custom query
with get_db_cursor() as cursor:
    cursor.execute("""
        SELECT t.team_name, AVG(gs.pts) as avg_points
        FROM game_stats gs
        JOIN teams t ON gs.team_id = t.team_id
        WHERE gs.rest_days >= 3
        GROUP BY t.team_name
        ORDER BY avg_points DESC
        LIMIT 10
    """)
    results = cursor.fetchall()
    for row in results:
        print(f"{row['team_name']}: {row['avg_points']:.1f} ppg")
```

### Example Queries

See [backend/setup/sports_odds_db/README.md](backend/setup/sports_odds_db/README.md) for more example queries including:
- Team performance analysis
- Rest days impact on scoring
- Head-to-head matchups

## Database Management

### Starting the Database
```bash
cd backend/setup/sports_odds_db
docker-compose up -d
```

### Stopping the Database
```bash
cd backend/setup/sports_odds_db
docker-compose down        # Stop but keep data
docker-compose down -v     # Stop and delete all data
```

### Accessing the Database Directly
```bash
cd backend/setup/sports_odds_db
docker-compose exec postgres psql -U $POSTGRES_USER -d $POSTGRES_DB
```

### Connection Details
All connection details are configured in `backend/.env`:
- **Host:** Set via `DB_HOST` (default: localhost)
- **Port:** Set via `DB_PORT` (default: 5433)
- **Database:** Set via `DB_NAME` (default: sports_odds)
- **User:** Set via `DB_USER` (default: postgres)
- **Password:** Set via `DB_PASSWORD` (CHANGE THIS!)

## Development

### Adding New Features

1. The database connection module ([db_connection.py](backend/db_connection.py)) provides:
   - Connection pooling
   - Context managers for safe connection handling
   - Helper functions for common queries

2. Add your data fetching scripts to:
   - `backend/daily/getters/` - For current/daily data
   - `backend/setup/getters/` - For historical data setup

### Environment Variables

All configuration is in [backend/.env](backend/.env):

**Database Connection (used by Python scripts):**
- `DB_HOST` - Database host (default: localhost)
- `DB_PORT` - Database port (default: 5433)
- `DB_NAME` - Database name (default: sports_odds)
- `DB_USER` - Database user (default: postgres)
- `DB_PASSWORD` - Database password (CHANGE THIS!)

**Docker Configuration (used by docker-compose):**
- `POSTGRES_USER` - Postgres user (should match DB_USER)
- `POSTGRES_PASSWORD` - Postgres password (should match DB_PASSWORD)
- `POSTGRES_DB` - Postgres database name (should match DB_NAME)

**Data Loading:**
- `CSV_PATH` - Path to CSV data file for initial load

**Important:** Never commit your `.env` file with real credentials to version control!

## Troubleshooting

### Database connection errors
- Ensure Docker is running: `docker ps`
- Check if the database container is up: `cd backend/setup/sports_odds_db && docker-compose ps`
- View container logs: `docker-compose logs postgres`

### Data loading issues
- Verify CSV file exists: `ls -lh backend/setup/sports_odds_db/data/kg_22-14_with_rest.csv`
- Check database logs: `cd backend/setup/sports_odds_db && docker-compose logs`

### Port conflicts
If port 5432 is already in use, edit `backend/setup/sports_odds_db/docker-compose.yml` and change the port mapping:
```yaml
ports:
  - "5433:5432"  # Use port 5433 instead
```
Then update `DB_PORT` in `backend/.env` to match.

## Data Source

Historical NBA game data (2014-2022) with:
- Game results and dates
- Team statistics (points, FG%, assists, rebounds)
- Rest days between games
- Home/away splits

## Next Steps

- Add API endpoints for data access
- Implement betting analysis algorithms
- Create data visualization dashboard
- Add real-time odds integration
- Develop predictive models

## License

[Add your license here]

## Contributing

[Add contribution guidelines here]
