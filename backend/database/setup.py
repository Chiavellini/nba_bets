#!/usr/bin/env python3
"""
Database setup script for NBA Bets project.
This script orchestrates the complete database setup process.

Usage:
    python db_setup.py
"""

import os
import sys
import subprocess
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def check_docker():
    """Check if Docker is installed and running."""
    try:
        result = subprocess.run(['docker', '--version'],
                              capture_output=True, text=True, check=True)
        print(f"✓ Docker found: {result.stdout.strip()}")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("✗ Docker not found or not running")
        print("  Please install Docker: https://docs.docker.com/get-docker/")
        return False

def check_docker_compose():
    """Check if Docker Compose is available."""
    try:
        result = subprocess.run(['docker-compose', '--version'],
                              capture_output=True, text=True, check=True)
        print(f"✓ Docker Compose found: {result.stdout.strip()}")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("✗ Docker Compose not found")
        print("  Please install Docker Compose: https://docs.docker.com/compose/install/")
        return False

def check_csv_data():
    """Check if the CSV data file exists."""
    csv_path = Path("database/data/kg_22-14_with_rest.csv")
    if csv_path.exists():
        size_mb = csv_path.stat().st_size / (1024 * 1024)
        print(f"✓ CSV data found: {csv_path} ({size_mb:.2f} MB)")
        return True
    else:
        print(f"✗ CSV data not found at: {csv_path}")
        print("  Please place your CSV file in database/data/")
        return False

def start_database():
    """Start the PostgreSQL database using Docker Compose."""
    print("\nStarting PostgreSQL database...")
    try:
        os.chdir("database")
        result = subprocess.run(['docker-compose', 'up', '-d'],
                              capture_output=True, text=True, check=True)
        print("✓ Database container started successfully")
        print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to start database: {e}")
        print(e.stderr)
        return False
    finally:
        os.chdir("..")

def install_loader_dependencies():
    """Install dependencies needed for data loading."""
    print("\nInstalling data loader dependencies...")
    try:
        result = subprocess.run([sys.executable, '-m', 'pip', 'install',
                               'pandas', 'psycopg2-binary', 'aiohttp'],
                              capture_output=True, text=True, check=True)
        print("✓ Dependencies installed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to install dependencies: {e}")
        print(e.stderr)
        return False

def generate_team_seasons_csv():
    """Generate all_seasons.csv by running fetch_team_seasons.py."""
    print("\nGenerating team season statistics CSV...")
    print("This will fetch data from NBA API and may take a few minutes...")

    try:
        # Change to the data_sources directory
        os.chdir("database/data_sources")

        result = subprocess.run([sys.executable, 'fetch_team_seasons.py'],
                              capture_output=True, text=True, check=True,
                              timeout=600)  # 10 minute timeout
        print("✓ Team seasons CSV generated successfully")
        print(result.stdout)

        # Verify the file was created
        csv_path = '../data/all_seasons.csv'
        if os.path.exists(csv_path):
            size_mb = os.path.getsize(csv_path) / (1024 * 1024)
            print(f"  ✓ Generated all_seasons.csv ({size_mb:.2f} MB)")
            return True
        else:
            print(f"  ✗ all_seasons.csv not found after generation")
            return False

    except subprocess.TimeoutExpired:
        print("✗ Team seasons generation timed out (>10 minutes)")
        print("  You may run it manually: cd database/data_sources && python fetch_team_seasons.py")
        return False
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to generate team seasons: {e}")
        print(e.stderr)
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False
    finally:
        os.chdir("../..")

def load_data():
    """Load data into the database."""
    print("\nLoading data into database...")
    print("This may take a few minutes...")
    try:
        # Change to the scripts directory
        os.chdir("database/scripts")

        result = subprocess.run([sys.executable, 'load_data.py'],
                              capture_output=True, text=True, check=True)
        print("✓ Data loaded successfully")
        print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to load data: {e}")
        print(e.stderr)
        return False
    finally:
        os.chdir("../..")

def verify_database():
    """Verify database is accessible and contains data."""
    print("\nVerifying database...")
    try:
        import psycopg2

        conn = psycopg2.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            port=os.getenv('DB_PORT', '5433'),  # Fixed: changed from 5432 to 5433
            database=os.getenv('DB_NAME', 'sports_odds'),
            user=os.getenv('DB_USER', 'odds_user'),
            password=os.getenv('DB_PASSWORD', 'changeme')
        )

        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM teams")
        teams_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM games")
        games_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM game_stats")
        stats_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM team_season_stats")
        team_season_stats_count = cursor.fetchone()[0]

        cursor.close()
        conn.close()

        print(f"✓ Database verified:")
        print(f"  - Teams: {teams_count}")
        print(f"  - Games: {games_count}")
        print(f"  - Game Stats: {stats_count}")
        print(f"  - Team Season Stats: {team_season_stats_count}")
        if team_season_stats_count == 0:
            print("  ⚠️  WARNING: team_season_stats table is empty!")
        return True

    except Exception as e:
        print(f"✗ Database verification failed: {e}")
        return False

def verify_environment():
    """Verify environment variables are properly configured."""
    print("Verifying environment configuration...")
    try:
        result = subprocess.run([sys.executable, 'verify_env.py'],
                              capture_output=True, text=True)
        print(result.stdout)
        if result.returncode != 0:
            print("✗ Environment verification failed")
            return False
        return True
    except Exception as e:
        print(f"⚠️  Could not run environment verification: {e}")
        print("Continuing anyway...")
        return True

def main():
    """Main setup workflow."""
    print("=" * 60)
    print("NBA Bets - Database Setup")
    print("=" * 60)

    # Verify environment
    print("\n1. Verifying environment variables...")
    if not verify_environment():
        print("\n✗ Please fix environment variables in backend/.env")
        sys.exit(1)

    # Pre-flight checks
    print("\n2. Running pre-flight checks...")
    if not all([check_docker(), check_docker_compose(), check_csv_data()]):
        print("\n✗ Pre-flight checks failed. Please resolve the issues above.")
        sys.exit(1)

    # Start database
    print("\n3. Starting database...")
    if not start_database():
        print("\n✗ Database startup failed.")
        sys.exit(1)

    # Wait a moment for database to be ready
    print("\nWaiting for database to be ready...")
    import time
    time.sleep(5)

    # Install dependencies for data loading
    print("\n4. Installing dependencies...")
    if not install_loader_dependencies():
        print("\n✗ Dependency installation failed.")
        sys.exit(1)

    # Generate team seasons CSV
    print("\n5. Generating team season statistics...")
    if not generate_team_seasons_csv():
        print("\n⚠️  Team seasons generation failed or timed out.")
        print("    The database will be set up without team_season_stats table.")
        print("    You can generate it later by running: cd setup/getters && python teams_h.py")
        # Don't exit - continue with partial setup

    # Load data
    print("\n6. Loading data...")
    if not load_data():
        print("\n✗ Data loading failed.")
        sys.exit(1)

    # Verify
    print("\n7. Verifying setup...")
    if not verify_database():
        print("\n✗ Verification failed.")
        sys.exit(1)

    print("\n" + "=" * 60)
    print("✓ Database setup complete!")
    print("=" * 60)
    print("\nConnection details:")
    print(f"  Host: {os.getenv('DB_HOST', 'localhost')}")
    print(f"  Port: {os.getenv('DB_PORT', '5432')}")
    print(f"  Database: {os.getenv('DB_NAME', 'sports_odds')}")
    print(f"  User: {os.getenv('DB_USER', 'odds_user')}")
    print("\nTo stop the database:")
    print("  cd setup/sports_odds_db && docker-compose down")
    print("\nTo stop and remove all data:")
    print("  cd setup/sports_odds_db && docker-compose down -v")

if __name__ == '__main__':
    main()
