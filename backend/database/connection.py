"""
Database connection module for NBA Bets project.
Provides connection pooling and helper functions for database operations.
"""

import os
import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Database configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': os.getenv('DB_PORT', '5432'),
    'database': os.getenv('DB_NAME', 'sports_odds'),
    'user': os.getenv('DB_USER', 'odds_user'),
    'password': os.getenv('DB_PASSWORD', 'changeme')
}

# Connection pool (lazy initialization)
_connection_pool = None

def get_connection_pool(minconn=1, maxconn=10):
    """
    Get or create the connection pool.

    Args:
        minconn: Minimum number of connections in the pool
        maxconn: Maximum number of connections in the pool

    Returns:
        SimpleConnectionPool instance
    """
    global _connection_pool

    if _connection_pool is None:
        _connection_pool = psycopg2.pool.SimpleConnectionPool(
            minconn,
            maxconn,
            **DB_CONFIG
        )

    return _connection_pool

@contextmanager
def get_db_connection():
    """
    Context manager for database connections.
    Automatically handles connection acquisition and release.

    Usage:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM teams")
            results = cursor.fetchall()
    """
    pool = get_connection_pool()
    conn = pool.getconn()

    try:
        yield conn
    finally:
        pool.putconn(conn)

# Alias for compatibility
get_connection = get_db_connection

@contextmanager
def get_db_cursor(dict_cursor=True):
    """
    Context manager for database cursors.
    Automatically handles connection, commit/rollback, and cleanup.

    Args:
        dict_cursor: If True, returns results as dictionaries instead of tuples

    Usage:
        with get_db_cursor() as cursor:
            cursor.execute("SELECT * FROM teams WHERE team_id = %s", (team_id,))
            team = cursor.fetchone()
    """
    with get_db_connection() as conn:
        cursor_factory = RealDictCursor if dict_cursor else None
        cursor = conn.cursor(cursor_factory=cursor_factory)

        try:
            yield cursor
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()

def execute_query(query, params=None, dict_cursor=True):
    """
    Execute a SELECT query and return all results.

    Args:
        query: SQL query string
        params: Query parameters (optional)
        dict_cursor: If True, returns results as dictionaries

    Returns:
        List of results (tuples or dicts)
    """
    with get_db_cursor(dict_cursor=dict_cursor) as cursor:
        cursor.execute(query, params)
        return cursor.fetchall()

def execute_single(query, params=None, dict_cursor=True):
    """
    Execute a SELECT query and return a single result.

    Args:
        query: SQL query string
        params: Query parameters (optional)
        dict_cursor: If True, returns result as dictionary

    Returns:
        Single result (tuple or dict) or None
    """
    with get_db_cursor(dict_cursor=dict_cursor) as cursor:
        cursor.execute(query, params)
        return cursor.fetchone()

def execute_update(query, params=None):
    """
    Execute an INSERT, UPDATE, or DELETE query.

    Args:
        query: SQL query string
        params: Query parameters (optional)

    Returns:
        Number of affected rows
    """
    with get_db_cursor() as cursor:
        cursor.execute(query, params)
        return cursor.rowcount

def close_connection_pool():
    """
    Close all connections in the pool.
    Should be called when shutting down the application.
    """
    global _connection_pool

    if _connection_pool is not None:
        _connection_pool.closeall()
        _connection_pool = None

# Example queries
def get_team_by_id(team_id):
    """Get team information by team_id."""
    query = "SELECT * FROM teams WHERE team_id = %s"
    return execute_single(query, (team_id,))

def get_all_teams():
    """Get all teams."""
    query = "SELECT * FROM teams ORDER BY team_name"
    return execute_query(query)

def get_games_by_team(team_id, limit=10):
    """Get recent games for a team."""
    query = """
        SELECT g.*,
               home.abbreviation as home_team,
               away.abbreviation as away_team
        FROM games g
        JOIN teams home ON g.home_team_id = home.team_id
        JOIN teams away ON g.away_team_id = away.team_id
        WHERE g.home_team_id = %s OR g.away_team_id = %s
        ORDER BY g.game_date DESC
        LIMIT %s
    """
    return execute_query(query, (team_id, team_id, limit))

def get_game_stats(game_id):
    """Get stats for both teams in a game."""
    query = """
        SELECT gs.*, t.abbreviation, t.team_name
        FROM game_stats gs
        JOIN teams t ON gs.team_id = t.team_id
        WHERE gs.game_id = %s
    """
    return execute_query(query, (game_id,))

# Team season stats queries
def get_team_season_stats(team_id, season=None):
    """Get season stats for a team. If season is None, get all seasons."""
    if season:
        query = """
            SELECT tss.*, t.abbreviation, t.team_name
            FROM team_season_stats tss
            JOIN teams t ON tss.team_id = t.team_id
            WHERE tss.team_id = %s AND tss.season = %s
        """
        return execute_single(query, (team_id, season))
    else:
        query = """
            SELECT tss.*, t.abbreviation, t.team_name
            FROM team_season_stats tss
            JOIN teams t ON tss.team_id = t.team_id
            WHERE tss.team_id = %s
            ORDER BY tss.season DESC
        """
        return execute_query(query, (team_id,))

def get_season_leaders(season, stat='pts_avg', limit=10):
    """Get top teams for a specific stat in a season."""
    query = f"""
        SELECT tss.*, t.abbreviation, t.team_name
        FROM team_season_stats tss
        JOIN teams t ON tss.team_id = t.team_id
        WHERE tss.season = %s AND tss.{stat} IS NOT NULL
        ORDER BY tss.{stat} DESC
        LIMIT %s
    """
    return execute_query(query, (season, limit))

def get_team_rest_analysis(team_id, season):
    """Get rest day performance analysis for a team in a season."""
    query = """
        SELECT
            season,
            -- 0 days rest
            rest_0_gp, rest_0_w, rest_0_l, rest_0_w_pct, rest_0_pts,
            -- 1 day rest
            rest_1_gp, rest_1_w, rest_1_l, rest_1_w_pct, rest_1_pts,
            -- 2 days rest
            rest_2_gp, rest_2_w, rest_2_l, rest_2_w_pct, rest_2_pts,
            -- 3 days rest
            rest_3_gp, rest_3_w, rest_3_l, rest_3_w_pct, rest_3_pts,
            -- 4+ days rest
            rest_4plus_gp, rest_4plus_w, rest_4plus_l, rest_4plus_w_pct, rest_4plus_pts
        FROM team_season_stats
        WHERE team_id = %s AND season = %s
    """
    return execute_single(query, (team_id, season))

def compare_teams_season(team_id_1, team_id_2, season):
    """Compare two teams' stats in a specific season."""
    query = """
        SELECT
            t.abbreviation as team,
            tss.*
        FROM team_season_stats tss
        JOIN teams t ON tss.team_id = t.team_id
        WHERE tss.team_id IN (%s, %s) AND tss.season = %s
        ORDER BY tss.w_pct DESC
    """
    return execute_query(query, (team_id_1, team_id_2, season))

def get_all_seasons():
    """Get list of all available seasons."""
    query = "SELECT DISTINCT season FROM team_season_stats ORDER BY season DESC"
    return execute_query(query)

if __name__ == '__main__':
    # Test the connection
    print("Testing database connection...")

    try:
        teams = get_all_teams()
        print(f"✓ Successfully connected to database")
        print(f"✓ Found {len(teams)} teams")

        if teams:
            print("\nSample team:")
            print(f"  {teams[0]['team_name']} ({teams[0]['abbreviation']})")

    except Exception as e:
        print(f"✗ Connection failed: {e}")
    finally:
        close_connection_pool()
