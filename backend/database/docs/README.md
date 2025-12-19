# Sports Odds Database

PostgreSQL database for NBA game data with normalized schema.

## Schema

```
teams (30 rows)
├── team_id (PK)
├── abbreviation
├── team_name
├── city
├── conference
└── division

games (~26k rows)
├── game_id (PK)
├── game_date
├── season
├── home_team_id (FK → teams)
├── away_team_id (FK → teams)
├── home_team_wins
└── game_status

game_stats (~53k rows - 2 per game)
├── game_id (FK → games)
├── team_id (FK → teams)
├── is_home
├── pts, fg_pct, ft_pct, fg3_pct, ast, reb
└── rest_days
```

## Setup

### 1. Start the database

```bash
docker-compose up -d
```

This creates the database and runs `init_scripts/01_schema.sql` automatically.

### 2. Copy your CSV to the data folder

```bash
mkdir -p data
cp /path/to/kg_22-14_with_rest.csv data/
```

### 3. Load the data

```bash
# Install dependencies
pip install -r requirements.txt

# Run the loader
python load_data.py
```

Or with environment variables if your setup differs:

```bash
DB_HOST=localhost DB_PORT=5432 CSV_PATH=./data/kg_22-14_with_rest.csv python load_data.py
```

### 4. Verify

```bash
docker-compose exec postgres psql -U odds_user -d sports_odds -c "SELECT COUNT(*) FROM games;"
```

## Example Queries

### Get all games for a team
```sql
SELECT g.game_date, 
       home.abbreviation as home_team,
       away.abbreviation as away_team,
       gs.pts,
       gs.rest_days
FROM game_stats gs
JOIN games g ON gs.game_id = g.game_id
JOIN teams home ON g.home_team_id = home.team_id
JOIN teams away ON g.away_team_id = away.team_id
WHERE gs.team_id = 1610612747  -- Lakers
ORDER BY g.game_date DESC
LIMIT 10;
```

### Compare rest day impact on scoring
```sql
SELECT rest_days, 
       ROUND(AVG(pts), 1) as avg_pts,
       COUNT(*) as games
FROM game_stats
WHERE rest_days IS NOT NULL
GROUP BY rest_days
ORDER BY rest_days;
```

### Head-to-head matchups
```sql
SELECT g.game_date,
       g.season,
       CASE WHEN g.home_team_wins THEN 'LAL' ELSE 'BOS' END as winner,
       home_stats.pts as lal_pts,
       away_stats.pts as bos_pts
FROM games g
JOIN game_stats home_stats ON g.game_id = home_stats.game_id AND home_stats.is_home = true
JOIN game_stats away_stats ON g.game_id = away_stats.game_id AND away_stats.is_home = false
WHERE g.home_team_id = 1610612747 AND g.away_team_id = 1610612738  -- LAL vs BOS at LAL
   OR g.home_team_id = 1610612738 AND g.away_team_id = 1610612747  -- BOS vs LAL at BOS
ORDER BY g.game_date DESC;
```

## Connection Details

All credentials are configured via environment variables in `backend/.env`:
- **Host:** `$DB_HOST` (default: localhost)
- **Port:** `$DB_PORT` (default: 5433)
- **Database:** `$DB_NAME` (default: sports_odds)
- **User:** `$DB_USER` (default: postgres)
- **Password:** `$DB_PASSWORD` (set in .env)

The docker-compose.yml reads from `backend/.env` automatically.

## Stopping

```bash
docker-compose down        # Stop but keep data
docker-compose down -v     # Stop and delete data
```
