#!/usr/bin/env python3
"""
Transform the flat CSV into normalized tables and load into Postgres.
Run this after the database is up: docker-compose exec postgres python /data/load_data.py
Or run locally with: python load_data.py
"""

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
import os

# Database connection
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': os.getenv('DB_PORT', '5432'),
    'database': os.getenv('DB_NAME', 'sports_odds'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'Messi101010!!!')
}

def load_csv(filepath):
    """Load and prepare the CSV data."""
    print(f"Loading CSV from {filepath}...")
    df = pd.read_csv(filepath)
    df['GAME_DATE_EST'] = pd.to_datetime(df['GAME_DATE_EST']).dt.date
    print(f"Loaded {len(df)} games")
    return df

def transform_to_games(df):
    """Extract games table data."""
    games = df[[
        'GAME_ID', 'GAME_DATE_EST', 'SEASON', 
        'HOME_TEAM_ID', 'VISITOR_TEAM_ID', 'HOME_TEAM_WINS', 'GAME_STATUS_TEXT'
    ]].copy()
    
    games.columns = [
        'game_id', 'game_date', 'season',
        'home_team_id', 'away_team_id', 'home_team_wins', 'game_status'
    ]
    
    games['home_team_wins'] = games['home_team_wins'].astype(bool)
    
    # Remove duplicates (shouldn't be any, but just in case)
    games = games.drop_duplicates(subset=['game_id'])
    
    print(f"Transformed {len(games)} games")
    return games

def transform_to_game_stats(df):
    """Extract game_stats table data (2 rows per game)."""

    # Home team stats - use TEAM_ID_home from CSV
    home_stats = df[[
        'GAME_ID', 'TEAM_ID_home',
        'PTS_home', 'FG_PCT_home', 'FT_PCT_home', 'FG3_PCT_home',
        'AST_home', 'REB_home', 'REST_DAYS_home'
    ]].copy()

    home_stats.columns = [
        'game_id', 'team_id',
        'pts', 'fg_pct', 'ft_pct', 'fg3_pct',
        'ast', 'reb', 'rest_days'
    ]
    home_stats['is_home'] = True

    # Away team stats - use TEAM_ID_away from CSV
    away_stats = df[[
        'GAME_ID', 'TEAM_ID_away',
        'PTS_away', 'FG_PCT_away', 'FT_PCT_away', 'FG3_PCT_away',
        'AST_away', 'REB_away', 'REST_DAYS_away'
    ]].copy()

    away_stats.columns = [
        'game_id', 'team_id',
        'pts', 'fg_pct', 'ft_pct', 'fg3_pct',
        'ast', 'reb', 'rest_days'
    ]
    away_stats['is_home'] = False

    # Combine
    game_stats = pd.concat([home_stats, away_stats], ignore_index=True)

    # Convert numeric columns
    for col in ['pts', 'ast', 'reb', 'rest_days']:
        game_stats[col] = pd.to_numeric(game_stats[col], errors='coerce').astype('Int64')

    print(f"Transformed {len(game_stats)} game_stats rows ({len(game_stats)//2} games x 2)")
    return game_stats

def insert_games(conn, games_df):
    """Insert games into database."""
    cursor = conn.cursor()
    
    # Prepare data as list of tuples
    data = [
        (
            row['game_id'], row['game_date'], row['season'],
            row['home_team_id'], row['away_team_id'], 
            row['home_team_wins'], row['game_status']
        )
        for _, row in games_df.iterrows()
    ]
    
    query = """
        INSERT INTO games (game_id, game_date, season, home_team_id, away_team_id, home_team_wins, game_status)
        VALUES %s
        ON CONFLICT (game_id) DO NOTHING
    """
    
    execute_values(cursor, query, data, page_size=1000)
    conn.commit()
    print(f"Inserted {cursor.rowcount} games")
    cursor.close()

def insert_game_stats(conn, stats_df):
    """Insert game stats into database."""
    cursor = conn.cursor()
    
    # Handle NaN values - convert to None for SQL NULL
    def safe_value(val):
        if pd.isna(val):
            return None
        return val
    
    data = [
        (
            row['game_id'], row['team_id'], row['is_home'],
            safe_value(row['pts']), safe_value(row['fg_pct']), 
            safe_value(row['ft_pct']), safe_value(row['fg3_pct']),
            safe_value(row['ast']), safe_value(row['reb']), 
            safe_value(row['rest_days'])
        )
        for _, row in stats_df.iterrows()
    ]
    
    query = """
        INSERT INTO game_stats (game_id, team_id, is_home, pts, fg_pct, ft_pct, fg3_pct, ast, reb, rest_days)
        VALUES %s
        ON CONFLICT (game_id, team_id) DO NOTHING
    """
    
    execute_values(cursor, query, data, page_size=1000)
    conn.commit()
    print(f"Inserted {cursor.rowcount} game_stats rows")
    cursor.close()

def main():
    # Path to CSV - adjust as needed
    # Check multiple possible locations
    csv_path = os.getenv('CSV_PATH', '../data/kg_22-14_with_rest.csv')

    # Docker container path (first priority)
    if not os.path.exists(csv_path):
        csv_path = '/app/data/kg_22-14_with_rest.csv'

    # If CSV_PATH is relative and doesn't exist, try from scripts directory
    if not os.path.isabs(csv_path) and not os.path.exists(csv_path):
        csv_path = '../data/kg_22-14_with_rest.csv'

    # If still not found, try from backend root
    if not os.path.exists(csv_path):
        csv_path = '../../database/data/kg_22-14_with_rest.csv'

    # Last resort: Docker volume path (old location)
    if not os.path.exists(csv_path):
        csv_path = '/data/kg_22-14_with_rest.csv'

    # Load and transform
    df = load_csv(csv_path)
    games_df = transform_to_games(df)
    stats_df = transform_to_game_stats(df)
    
    # Connect and insert
    print(f"\nConnecting to database at {DB_CONFIG['host']}:{DB_CONFIG['port']}...")
    conn = psycopg2.connect(**DB_CONFIG)
    
    try:
        print("\nInserting games...")
        insert_games(conn, games_df)

        print("\nInserting game stats...")
        insert_game_stats(conn, stats_df)

        # Load team season stats if available
        # Try multiple paths to find all_seasons.csv
        script_dir = os.path.dirname(os.path.abspath(__file__))
        possible_paths = [
            '/app/data/all_seasons.csv',  # Docker container path (priority)
            os.getenv('ALL_SEASONS_CSV_PATH'),
            os.path.join(script_dir, '../data/all_seasons.csv'),
            os.path.join(script_dir, '../../data/all_seasons.csv'),
            os.path.join(script_dir, '../../database/data/all_seasons.csv'),
            'data/all_seasons.csv',
            '../data/all_seasons.csv',
            '../../database/data/all_seasons.csv'
        ]
        
        all_seasons_path = None
        for path in possible_paths:
            if path and os.path.exists(path):
                all_seasons_path = os.path.abspath(path)
                break

        if all_seasons_path and os.path.exists(all_seasons_path):
            print(f"\nLoading team season stats from {all_seasons_path}...")
            import subprocess
            import sys

            # Execute load_team_seasons.py with explicit CSV path
            script_path = os.path.join(script_dir, 'load_team_seasons.py')
            try:
                # Set environment variable so load_team_seasons.py can find the CSV
                env = os.environ.copy()
                env['ALL_SEASONS_CSV_PATH'] = all_seasons_path
                
                result = subprocess.run(
                    [sys.executable, script_path],
                    capture_output=True,
                    text=True,
                    check=True,  # Raise exception on non-zero exit
                    env=env,
                    cwd=script_dir  # Run from scripts directory
                )
                print(result.stdout)
                if result.stderr:
                    print("stderr:", result.stderr)
                print("✓ Team season stats loaded successfully")
            except subprocess.CalledProcessError as e:
                print(f"✗ Failed to load team season stats")
                print(f"  Exit code: {e.returncode}")
                if e.stdout:
                    print(f"  stdout:\n{e.stdout}")
                if e.stderr:
                    print(f"  stderr:\n{e.stderr}")
                print(f"  CSV path attempted: {all_seasons_path}")
                print("  You can load them manually: python database/scripts/load_team_seasons.py")
                # Don't fail the entire setup, just warn
            except Exception as e:
                print(f"✗ Unexpected error loading team season stats: {e}")
                print(f"  CSV path attempted: {all_seasons_path}")
                import traceback
                traceback.print_exc()
                print("  You can load them manually: python database/scripts/load_team_seasons.py")
        else:
            print("\n⚠️  Skipping team season stats (all_seasons.csv not found)")
            print("    Generate it by running: cd database/data_sources && python fetch_team_seasons.py")
            print("    Then reload data with: python database/scripts/reload_data.py")

        # Clean up incomplete data
        print("\nCleaning incomplete data...")
        cursor = conn.cursor()

        # First, delete game_stats with NULL values
        cursor.execute("""
            DELETE FROM game_stats
            WHERE game_id IN (
                SELECT DISTINCT game_id
                FROM game_stats
                WHERE pts IS NULL
                   OR fg_pct IS NULL
                   OR ft_pct IS NULL
                   OR fg3_pct IS NULL
                   OR ast IS NULL
                   OR reb IS NULL
                   OR rest_days IS NULL
            )
        """)
        deleted_stats = cursor.rowcount
        print(f"  Deleted {deleted_stats} incomplete game_stats records")

        # Then, delete games that no longer have game_stats
        cursor.execute("""
            DELETE FROM games
            WHERE NOT EXISTS (
                SELECT 1 FROM game_stats gs WHERE gs.game_id = games.game_id
            )
        """)
        deleted_games = cursor.rowcount
        print(f"  Deleted {deleted_games} games without stats")

        conn.commit()
        print("✓ Data cleanup complete")

        print("\nDone! Verifying counts...")
        cursor.execute("SELECT COUNT(*) FROM games")
        print(f"  Games: {cursor.fetchone()[0]}")
        cursor.execute("SELECT COUNT(*) FROM game_stats")
        print(f"  Game stats: {cursor.fetchone()[0]}")
        cursor.execute("SELECT COUNT(*) FROM teams")
        print(f"  Teams: {cursor.fetchone()[0]}")
        cursor.execute("SELECT COUNT(*) FROM team_season_stats")
        print(f"  Team season stats: {cursor.fetchone()[0]}")
        cursor.close()

    finally:
        conn.close()

if __name__ == '__main__':
    main()
