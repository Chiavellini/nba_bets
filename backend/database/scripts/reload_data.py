#!/usr/bin/env python3
"""
Reload data script - clears and reloads all game data.
This is useful when the data loading logic has been fixed.
"""

import os
import sys
from dotenv import load_dotenv
import psycopg2

# Load environment variables
load_dotenv()

DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': os.getenv('DB_PORT', '5433'),
    'database': os.getenv('DB_NAME', 'sports_odds'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'Messi101010!!!')
}

def clear_data():
    """Clear all data from games, game_stats, and team_season_stats tables."""
    print("Connecting to database...")
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()

    try:
        print("Clearing game_stats table...")
        cursor.execute("DELETE FROM game_stats")
        print(f"  Deleted {cursor.rowcount} rows")

        print("Clearing games table...")
        cursor.execute("DELETE FROM games")
        print(f"  Deleted {cursor.rowcount} rows")

        print("Clearing team_season_stats table...")
        cursor.execute("DELETE FROM team_season_stats")
        print(f"  Deleted {cursor.rowcount} rows")

        conn.commit()
        print("✓ Data cleared successfully")
        return True

    except Exception as e:
        print(f"✗ Error clearing data: {e}")
        conn.rollback()
        return False

    finally:
        cursor.close()
        conn.close()

def reload_data():
    """Reload data using the load_data.py script."""
    print("\nReloading data...")
    print("This may take a few minutes...")

    import subprocess

    try:
        # Execute load_data.py from current directory (should be database/scripts)
        result = subprocess.run([sys.executable, 'load_data.py'],
                              capture_output=True, text=True, check=True)
        print("✓ Data reloaded successfully")
        print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to reload data: {e}")
        if e.stdout:
            print("stdout:", e.stdout)
        if e.stderr:
            print("stderr:", e.stderr)
        return False

def verify():
    """Verify the data was loaded correctly."""
    print("\nVerifying data...")
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT COUNT(*) FROM teams")
        teams = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM games")
        games = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM game_stats")
        stats = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM team_season_stats")
        team_seasons = cursor.fetchone()[0]

        # Check for NULL values in game_stats
        cursor.execute("""
            SELECT
                COUNT(*) as total,
                COUNT(pts) as pts_count,
                COUNT(fg_pct) as fg_pct_count,
                COUNT(ast) as ast_count,
                COUNT(reb) as reb_count
            FROM game_stats
        """)
        stat_counts = cursor.fetchone()

        print(f"✓ Data verification:")
        print(f"  Teams: {teams}")
        print(f"  Games: {games}")
        print(f"  Game Stats: {stats}")
        print(f"  Team Season Stats: {team_seasons}")
        print(f"\n  Game Stats completeness:")
        print(f"    Total rows: {stat_counts[0]}")
        print(f"    With PTS: {stat_counts[1]} ({stat_counts[1]/stat_counts[0]*100:.1f}%)")
        print(f"    With FG_PCT: {stat_counts[2]} ({stat_counts[2]/stat_counts[0]*100:.1f}%)")
        print(f"    With AST: {stat_counts[3]} ({stat_counts[3]/stat_counts[0]*100:.1f}%)")
        print(f"    With REB: {stat_counts[4]} ({stat_counts[4]/stat_counts[0]*100:.1f}%)")

        return True

    except Exception as e:
        print(f"✗ Verification failed: {e}")
        return False

    finally:
        cursor.close()
        conn.close()

def main():
    print("=" * 60)
    print("NBA Bets - Data Reload")
    print("=" * 60)

    # Clear existing data
    print("\n1. Clearing existing data...")
    if not clear_data():
        print("\n✗ Failed to clear data")
        sys.exit(1)

    # Reload data
    print("\n2. Reloading data...")
    if not reload_data():
        print("\n✗ Failed to reload data")
        sys.exit(1)

    # Verify
    print("\n3. Verifying data...")
    if not verify():
        print("\n✗ Verification failed")
        sys.exit(1)

    print("\n" + "=" * 60)
    print("✓ Data reload complete!")
    print("=" * 60)
    print("\nRefresh TablePlus to see the updated data.")

if __name__ == '__main__':
    main()
