#!/usr/bin/env python3
"""
NBA Weekly Game Statistics Fetcher - Season 2025-26

This script fetches NBA game statistics from the official NBA Stats API
for the current regular season (2025-26). It is designed to run once per week
and will only add new games to the existing CSV file.

Usage:
    python fetch_games.py

Output:
    weekly/games_2025-26.csv - All played games for the season
"""

import os
import pandas as pd
import requests
import time
from datetime import datetime, timedelta
from typing import Optional
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Configuration
# Note: If this fails, you may need to verify the season is correct.
# Current season as of Dec 2024 is 2024-25, next season 2025-26 starts Oct 2025
SEASON = '2025-26'
SEASON_TYPE = 'Regular Season'
NBA_BASE_URL = 'https://stats.nba.com/stats'
LEAGUE_ID = '00'

# Required headers for NBA Stats API
HEADERS = {
    'Host': 'stats.nba.com',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'application/json, text/plain, */*',
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept-Encoding': 'gzip, deflate, br',
    'x-nba-stats-origin': 'stats',
    'x-nba-stats-token': 'true',
    'Origin': 'https://www.nba.com',
    'Referer': 'https://www.nba.com/',
    'Connection': 'keep-alive',
}

# Output directory (same folder as script)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = SCRIPT_DIR
OUTPUT_FILE = os.path.join(OUTPUT_DIR, f'games_{SEASON}.csv')


def create_session() -> requests.Session:
    """Create a requests session with retry logic."""
    session = requests.Session()

    retry_strategy = Retry(
        total=3,
        backoff_factor=1.0,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        raise_on_status=False
    )

    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update(HEADERS)

    return session


def fetch_season_games(session: requests.Session) -> Optional[pd.DataFrame]:
    """
    Fetch ALL games for the 2025-26 season using LeagueGameFinder.

    Returns:
        DataFrame with all games for the season, or None on failure
    """
    endpoint = f"{NBA_BASE_URL}/leaguegamefinder"

    params = {
        'LeagueID': LEAGUE_ID,
        'Season': SEASON,
        'SeasonType': SEASON_TYPE,
        'PlayerOrTeam': 'T',  # Team-level stats
    }

    try:
        print(f"Fetching games for season {SEASON}...")
        print("  (This may take a moment, the API can be slow...)")
        # Add a small delay before request (NBA API sometimes needs this)
        time.sleep(0.5)
        # Increased timeout to 120 seconds (API can be slow with large datasets)
        response = session.get(endpoint, params=params, timeout=120)

        if response.status_code == 429:
            print("Rate limited, waiting 10 seconds...")
            time.sleep(10)
            response = session.get(endpoint, params=params, timeout=120)

        if response.status_code != 200:
            print(f"API error: HTTP {response.status_code}")
            return None

        data = response.json()
        result_sets = data.get('resultSets', [])

        if not result_sets:
            print("No data returned from API")
            return None

        # Find LeagueGameFinderResults
        for rs in result_sets:
            if rs.get('name') == 'LeagueGameFinderResults':
                headers = rs.get('headers', [])
                rows = rs.get('rowSet', [])

                if not rows:
                    print("No games found")
                    return None

                df = pd.DataFrame(rows, columns=headers)
                print(f"✓ Fetched {len(df)} team-game records from API")
                return df

        print("LeagueGameFinderResults not found in API response")
        return None

    except requests.exceptions.Timeout:
        print("✗ Request timed out. The NBA API is slow or unavailable.")
        print("  Try running the script again in a few minutes.")
        return None
    except requests.exceptions.RequestException as e:
        print(f"✗ Network error: {e}")
        print("  Check your internet connection and try again.")
        return None
    except Exception as e:
        print(f"✗ Error fetching games: {e}")
        print(f"  Error type: {type(e).__name__}")
        return None


def process_season_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Process raw API data into game-level format with home/visitor stats.

    The API returns team-game rows (2 per game). We combine them into
    single game records.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    df = df.copy()

    # Convert date
    df['GAME_DATE'] = pd.to_datetime(df['GAME_DATE'])

    # Filter only played games (games with scores/status)
    # Check if WL (Win/Loss) column exists and is not null
    if 'WL' in df.columns:
        df = df[df['WL'].notna()].copy()
    # Alternative: check if PTS exists and is not null
    elif 'PTS' in df.columns:
        df = df[df['PTS'].notna()].copy()

    if df.empty:
        print("No played games found in data")
        return pd.DataFrame()

    # Determine home/away from MATCHUP (contains "vs." for home, "@" for away)
    df['IS_HOME'] = df['MATCHUP'].str.contains(' vs\\. ', regex=True)

    # Split into home and away DataFrames
    home_df = df[df['IS_HOME']].copy()
    away_df = df[~df['IS_HOME']].copy()

    # Rename columns for merging
    home_cols = {
        'TEAM_NAME': 'home_team',
        'TEAM_ABBREVIATION': 'home_abbr',
        'TEAM_ID': 'home_team_id',
        'PTS': 'home_pts',
        'FGM': 'home_fg',
        'FGA': 'home_fga',
        'FG_PCT': 'home_fg_pct',
        'FG3M': 'home_fg3',
        'FG3A': 'home_fg3a',
        'FG3_PCT': 'home_fg3_pct',
        'FTM': 'home_ft',
        'FTA': 'home_fta',
        'FT_PCT': 'home_ft_pct',
        'OREB': 'home_orb',
        'DREB': 'home_drb',
        'REB': 'home_trb',
        'AST': 'home_ast',
        'STL': 'home_stl',
        'BLK': 'home_blk',
        'TOV': 'home_tov',
        'PF': 'home_pf',
        'PLUS_MINUS': 'home_plus_minus',
    }

    away_cols = {
        'TEAM_NAME': 'visitor_team',
        'TEAM_ABBREVIATION': 'visitor_abbr',
        'TEAM_ID': 'visitor_team_id',
        'PTS': 'visitor_pts',
        'FGM': 'visitor_fg',
        'FGA': 'visitor_fga',
        'FG_PCT': 'visitor_fg_pct',
        'FG3M': 'visitor_fg3',
        'FG3A': 'visitor_fg3a',
        'FG3_PCT': 'visitor_fg3_pct',
        'FTM': 'visitor_ft',
        'FTA': 'visitor_fta',
        'FT_PCT': 'visitor_ft_pct',
        'OREB': 'visitor_orb',
        'DREB': 'visitor_drb',
        'REB': 'visitor_trb',
        'AST': 'visitor_ast',
        'STL': 'visitor_stl',
        'BLK': 'visitor_blk',
        'TOV': 'visitor_tov',
        'PF': 'visitor_pf',
        'PLUS_MINUS': 'visitor_plus_minus',
    }

    # Prepare DataFrames for merge
    home_df = home_df.rename(columns=home_cols)
    away_df = away_df.rename(columns=away_cols)

    # Select columns to keep
    home_keep = ['GAME_ID', 'GAME_DATE'] + \
        [c for c in home_cols.values() if c in home_df.columns]
    away_keep = ['GAME_ID'] + \
        [c for c in away_cols.values() if c in away_df.columns]

    home_df = home_df[[c for c in home_keep if c in home_df.columns]]
    away_df = away_df[[c for c in away_keep if c in away_df.columns]]

    # Merge on GAME_ID
    games_df = pd.merge(home_df, away_df, on='GAME_ID', how='inner')

    # Format date
    games_df['date'] = games_df['GAME_DATE'].dt.strftime('%Y-%m-%d')

    # Add season column
    games_df['season'] = SEASON

    # Convert percentages to percentage format (0.456 -> 45.6)
    pct_cols = [c for c in games_df.columns if '_pct' in c.lower()]
    for col in pct_cols:
        if col in games_df.columns:
            games_df[col] = (games_df[col] * 100).round(1)

    # Sort by date
    games_df = games_df.sort_values('date').reset_index(drop=True)

    return games_df


def load_existing_csv() -> pd.DataFrame:
    """Load existing CSV file if it exists."""
    if os.path.exists(OUTPUT_FILE):
        try:
            df = pd.read_csv(OUTPUT_FILE)
            print(f"✓ Loaded {len(df)} existing games from {OUTPUT_FILE}")
            return df
        except Exception as e:
            print(f"⚠️  Error loading existing CSV: {e}")
            print("  Will create new file")
            return pd.DataFrame()
    else:
        print(f"No existing CSV found. Will create new file: {OUTPUT_FILE}")
        return pd.DataFrame()


def add_new_games(existing_df: pd.DataFrame, new_df: pd.DataFrame) -> pd.DataFrame:
    """
    Add only new games to the existing DataFrame.

    Args:
        existing_df: DataFrame with existing games
        new_df: DataFrame with all games from API

    Returns:
        Combined DataFrame with all games (no duplicates)
    """
    if existing_df.empty:
        print("No existing games. Using all fetched games.")
        return new_df

    if 'GAME_ID' not in existing_df.columns or 'GAME_ID' not in new_df.columns:
        print("⚠️  GAME_ID column missing. Cannot deduplicate.")
        return new_df

    # Get existing game IDs
    existing_game_ids = set(existing_df['GAME_ID'].unique())

    # Filter new games (not in existing)
    new_games = new_df[~new_df['GAME_ID'].isin(existing_game_ids)].copy()

    if new_games.empty:
        print("✓ No new games to add. All games already in CSV.")
        return existing_df

    print(f"✓ Found {len(new_games)} new games to add")

    # Combine existing and new games
    combined_df = pd.concat([existing_df, new_games], ignore_index=True)

    # Sort by date
    combined_df = combined_df.sort_values('date').reset_index(drop=True)

    return combined_df


def save_to_csv(df: pd.DataFrame) -> str:
    """
    Save DataFrame to CSV file.

    Args:
        df: DataFrame to save

    Returns:
        Path to saved file
    """
    # Define column order
    column_order = [
        'date', 'season', 'GAME_ID',
        'visitor_team', 'home_team',
        'visitor_abbr', 'home_abbr',
        'visitor_team_id', 'home_team_id',
        'visitor_pts', 'visitor_fg', 'visitor_fga', 'visitor_fg_pct',
        'visitor_fg3', 'visitor_fg3a', 'visitor_fg3_pct',
        'visitor_ft', 'visitor_fta', 'visitor_ft_pct',
        'visitor_orb', 'visitor_drb', 'visitor_trb',
        'visitor_ast', 'visitor_stl', 'visitor_blk', 'visitor_tov', 'visitor_pf',
        'visitor_plus_minus',
        'home_pts', 'home_fg', 'home_fga', 'home_fg_pct',
        'home_fg3', 'home_fg3a', 'home_fg3_pct',
        'home_ft', 'home_fta', 'home_ft_pct',
        'home_orb', 'home_drb', 'home_trb',
        'home_ast', 'home_stl', 'home_blk', 'home_tov', 'home_pf',
        'home_plus_minus',
    ]

    # Only include columns that exist
    output_cols = [c for c in column_order if c in df.columns]

    # Also include any extra columns not in our order
    extra_cols = [
        c for c in df.columns if c not in column_order and c != 'GAME_DATE']
    output_cols.extend(extra_cols)

    # Save to CSV
    df[output_cols].to_csv(OUTPUT_FILE, index=False)

    return OUTPUT_FILE


def main():
    """Main function to fetch and update games."""
    print("=" * 70)
    print(f"NBA WEEKLY GAME FETCHER - SEASON {SEASON}")
    print("=" * 70)
    print(f"Output file: {OUTPUT_FILE}")
    print("=" * 70 + "\n")

    # Load existing CSV
    existing_df = load_existing_csv()

    # Fetch games from API
    session = create_session()
    try:
        raw_df = fetch_season_games(session)

        if raw_df is None or raw_df.empty:
            print("\n✗ Failed to fetch games from API")
            return

        # Process data
        processed_df = process_season_data(raw_df)

        if processed_df.empty:
            print("\n✗ No played games found")
            return

        print(f"✓ Processed {len(processed_df)} played games")

        # Add only new games
        final_df = add_new_games(existing_df, processed_df)

        # Save to CSV
        saved_path = save_to_csv(final_df)

        # Summary
        total_games = len(final_df)
        existing_count = len(existing_df)
        new_count = total_games - existing_count

        print("\n" + "=" * 70)
        print("COMPLETE!")
        print("=" * 70)
        print(f"✓ Total games in CSV:     {total_games}")
        print(f"✓ Existing games:         {existing_count}")
        print(f"✓ New games added:        {new_count}")
        print(f"✓ File saved to:          {saved_path}")
        print("=" * 70 + "\n")

    finally:
        session.close()


if __name__ == "__main__":
    main()
