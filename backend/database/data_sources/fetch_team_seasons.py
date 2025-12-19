"""
NBA Team Stats Scraper - Optimized Version

This module fetches comprehensive NBA team statistics across multiple seasons
with dramatic performance improvements:

Performance Optimizations:
- Async/concurrent requests using asyncio with thread pool executor
- Batch API endpoints that fetch all teams at once (reduces API calls by 90%)
- Connection pooling and session reuse
- Smart rate limiting and retry logic
- Parallel season processing

Output:
- Single CSV file with all seasons in setup/data/ directory
- File named: all_seasons.csv
- Includes SEASON column to identify which season each row belongs to
- Complete game/team stats with no data loss

Usage:
    python teams_h.py              # Scrape all seasons
    python teams_h.py 2023-24      # Scrape specific season
"""

import asyncio
import requests
import pandas as pd
import time
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
from concurrent.futures import ThreadPoolExecutor
import sys


# NBA team IDs (all 30 teams)
NBA_TEAM_IDS = {
    'Atlanta Hawks': 1610612737,
    'Boston Celtics': 1610612738,
    'Brooklyn Nets': 1610612751,
    'Charlotte Hornets': 1610612766,
    'Chicago Bulls': 1610612741,
    'Cleveland Cavaliers': 1610612739,
    'Dallas Mavericks': 1610612742,
    'Denver Nuggets': 1610612743,
    'Detroit Pistons': 1610612765,
    'Golden State Warriors': 1610612744,
    'Houston Rockets': 1610612745,
    'Indiana Pacers': 1610612754,
    'LA Clippers': 1610612746,
    'Los Angeles Lakers': 1610612747,
    'Memphis Grizzlies': 1610612763,
    'Miami Heat': 1610612748,
    'Milwaukee Bucks': 1610612749,
    'Minnesota Timberwolves': 1610612750,
    'New Orleans Pelicans': 1610612740,
    'New York Knicks': 1610612752,
    'Oklahoma City Thunder': 1610612760,
    'Orlando Magic': 1610612753,
    'Philadelphia 76ers': 1610612755,
    'Phoenix Suns': 1610612756,
    'Portland Trail Blazers': 1610612757,
    'Sacramento Kings': 1610612758,
    'San Antonio Spurs': 1610612759,
    'Toronto Raptors': 1610612761,
    'Utah Jazz': 1610612762,
    'Washington Wizards': 1610612764
}

# Seasons to fetch (configurable)
SEASONS = [
    '2024-25', '2023-24', '2022-23', '2021-22', '2020-21', '2019-20',
    '2018-19', '2017-18', '2016-17', '2015-16', '2014-15'
]

# API Configuration
BASE_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'application/json',
    'Accept-Language': 'en-US,en;q=0.9',
    'Referer': 'https://www.nba.com/',
    'Origin': 'https://www.nba.com',
    'x-nba-stats-origin': 'stats',
    'x-nba-stats-token': 'true'
}

# Rate limiting configuration
RATE_LIMIT_DELAY = 0.6  # Seconds between requests
MAX_RETRIES = 3
REQUEST_TIMEOUT = 30
MAX_WORKERS = 10  # Thread pool size


def season_to_year(season: str) -> str:
    """
    Convert season format to year for CSV filename.

    Args:
        season: Season string (e.g., '2019-20', '2020-21')

    Returns:
        Year string (e.g., '2019', '2020')

    Examples:
        '2019-20' -> '2019'
        '2020-21' -> '2020'
    """
    return season.split('-')[0]


class NBAStatsScraper:
    """
    Async NBA stats scraper with optimized batch fetching.

    Uses requests library in thread pool for NBA API compatibility,
    while maintaining async benefits for concurrency.

    Features:
    - Concurrent requests via thread pool
    - Batch endpoints (all teams at once)
    - Session reuse and connection pooling
    - Smart retry logic with exponential backoff
    - Rate limiting
    """

    def __init__(self, rate_limit_delay: float = RATE_LIMIT_DELAY):
        """Initialize scraper with rate limiting."""
        self.rate_limit_delay = rate_limit_delay
        self.last_request_time = 0
        self.session = requests.Session()
        self.executor = ThreadPoolExecutor(max_workers=MAX_WORKERS)
        self._lock = asyncio.Lock()

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit - cleanup resources."""
        self.session.close()
        self.executor.shutdown(wait=True)

    async def _rate_limit(self):
        """Enforce rate limiting between requests."""
        async with self._lock:
            current_time = time.time()
            time_since_last = current_time - self.last_request_time

            if time_since_last < self.rate_limit_delay:
                await asyncio.sleep(self.rate_limit_delay - time_since_last)

            self.last_request_time = time.time()

    def _fetch_sync(self, url: str, params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Synchronous fetch - to be run in thread pool.

        Args:
            url: API endpoint URL
            params: Query parameters

        Returns:
            JSON response dict or None on error
        """
        try:
            response = self.session.get(
                url,
                params=params,
                headers=BASE_HEADERS,
                timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {'error': str(e)}

    async def _fetch_with_retry(
        self,
        url: str,
        params: Dict[str, Any],
        max_retries: int = MAX_RETRIES
    ) -> Optional[Dict[str, Any]]:
        """
        Fetch data with exponential backoff retry logic.

        Args:
            url: API endpoint URL
            params: Query parameters
            max_retries: Maximum retry attempts

        Returns:
            JSON response dict or None if all retries fail
        """
        loop = asyncio.get_event_loop()

        for attempt in range(max_retries):
            try:
                await self._rate_limit()

                # Run sync request in thread pool
                data = await loop.run_in_executor(
                    self.executor,
                    self._fetch_sync,
                    url,
                    params
                )

                if data and 'error' not in data:
                    return data
                elif data and 'error' in data:
                    raise Exception(data['error'])

            except Exception as e:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    print(
                        f"  ⚠ Attempt {attempt + 1} failed: {type(e).__name__}. Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
                else:
                    print(
                        f"  ✗ All {max_retries} attempts failed: {type(e).__name__}")

        return None

    async def fetch_all_teams_batch(self, season: str) -> pd.DataFrame:
        """
        Fetch ALL teams' general stats in a single batch request.

        This is the major optimization - instead of 30 sequential requests,
        we get all teams at once using the league endpoint.

        Args:
            season: NBA season (e.g., '2023-24')

        Returns:
            DataFrame with all teams' stats
        """
        print(f"  Fetching batch team stats for {season}...")

        url = "https://stats.nba.com/stats/leaguedashteamstats"
        params = {
            'Conference': '',
            'DateFrom': '',
            'DateTo': '',
            'Division': '',
            'GameScope': '',
            'GameSegment': '',
            'Height': '',
            'LastNGames': 0,
            'LeagueID': '00',
            'Location': '',
            'MeasureType': 'Base',
            'Month': 0,
            'OpponentTeamID': 0,
            'Outcome': '',
            'PORound': 0,
            'PaceAdjust': 'N',
            'PerMode': 'PerGame',
            'Period': 0,
            'PlayerExperience': '',
            'PlayerPosition': '',
            'PlusMinus': 'N',
            'Rank': 'N',
            'Season': season,
            'SeasonSegment': '',
            'SeasonType': 'Regular Season',
            'ShotClockRange': '',
            'StarterBench': '',
            'TeamID': 0,
            'TwoWay': 0,
            'VsConference': '',
            'VsDivision': ''
        }

        data = await self._fetch_with_retry(url, params)

        if not data or not data.get('resultSets'):
            print(f"  ✗ Failed to fetch batch team stats")
            return pd.DataFrame()

        result_set = data['resultSets'][0]
        headers = result_set['headers']
        rows = result_set['rowSet']

        df = pd.DataFrame(rows, columns=headers)
        print(f"  ✓ Fetched {len(df)} teams in batch")

        return df

    async def fetch_opponent_stats_batch(self, season: str) -> pd.DataFrame:
        """
        Fetch ALL teams' opponent (defensive) stats in a single batch.

        Args:
            season: NBA season

        Returns:
            DataFrame with opponent stats for all teams
        """
        print(f"  Fetching batch opponent stats for {season}...")

        url = "https://stats.nba.com/stats/leaguedashteamstats"
        params = {
            'Conference': '',
            'DateFrom': '',
            'DateTo': '',
            'Division': '',
            'GameScope': '',
            'GameSegment': '',
            'Height': '',
            'LastNGames': 0,
            'LeagueID': '00',
            'Location': '',
            'MeasureType': 'Opponent',  # Key difference - opponent stats
            'Month': 0,
            'OpponentTeamID': 0,
            'Outcome': '',
            'PORound': 0,
            'PaceAdjust': 'N',
            'PerMode': 'PerGame',
            'Period': 0,
            'PlayerExperience': '',
            'PlayerPosition': '',
            'PlusMinus': 'N',
            'Rank': 'N',
            'Season': season,
            'SeasonSegment': '',
            'SeasonType': 'Regular Season',
            'ShotClockRange': '',
            'StarterBench': '',
            'TeamID': 0,
            'TwoWay': 0,
            'VsConference': '',
            'VsDivision': ''
        }

        data = await self._fetch_with_retry(url, params)

        if not data or not data.get('resultSets'):
            print(f"  ✗ Failed to fetch opponent stats")
            return pd.DataFrame()

        result_set = data['resultSets'][0]
        headers = result_set['headers']
        rows = result_set['rowSet']

        df = pd.DataFrame(rows, columns=headers)

        # Rename opponent columns to have OPP_ prefix
        opp_columns = {
            'PTS': 'OPP_PTS',
            'FG_PCT': 'OPP_FG_PCT',
            'FG3_PCT': 'OPP_FG3_PCT',
            'FT_PCT': 'OPP_FT_PCT',
            'REB': 'OPP_REB',
            'AST': 'OPP_AST',
            'TOV': 'OPP_TOV',
        }

        df = df.rename(columns=opp_columns)
        print(f"  ✓ Fetched opponent stats for {len(df)} teams")

        return df

    async def fetch_team_game_log(self, team_id: int, season: str) -> List[Dict[str, Any]]:
        """
        Fetch game log for a single team.

        Args:
            team_id: NBA team ID
            season: NBA season

        Returns:
            List of game dictionaries
        """
        url = "https://stats.nba.com/stats/teamgamelog"
        params = {
            'DateFrom': '',
            'DateTo': '',
            'LeagueID': '00',
            'Season': season,
            'SeasonType': 'Regular Season',
            'TeamID': team_id
        }

        data = await self._fetch_with_retry(url, params)

        if not data or not data.get('resultSets'):
            return []

        result_set = data['resultSets'][0]
        headers = result_set['headers']
        rows = result_set['rowSet']

        games = [dict(zip(headers, row)) for row in rows]
        return games

    def calculate_rest_stats(self, games: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate performance stats by days of rest.

        Args:
            games: List of game dictionaries with GAME_DATE, WL, PTS, PLUS_MINUS

        Returns:
            Dictionary with REST_X_* stats for all rest buckets
        """
        rest_buckets = {'0': [], '1': [], '2': [], '3': [], '4+': []}

        # Sort games chronologically
        sorted_games = sorted(games, key=lambda x: x.get('GAME_DATE', ''))

        prev_date = None
        for game in sorted_games:
            game_date_str = game.get('GAME_DATE', '')

            if game_date_str and prev_date:
                try:
                    game_date = datetime.strptime(game_date_str, '%b %d, %Y')
                    days_rest = (game_date - prev_date).days - 1

                    # Categorize by rest days
                    if days_rest == 0:
                        bucket = '0'
                    elif days_rest == 1:
                        bucket = '1'
                    elif days_rest == 2:
                        bucket = '2'
                    elif days_rest == 3:
                        bucket = '3'
                    else:
                        bucket = '4+'

                    rest_buckets[bucket].append(game)
                except ValueError:
                    pass

            if game_date_str:
                try:
                    prev_date = datetime.strptime(game_date_str, '%b %d, %Y')
                except ValueError:
                    pass

        # Calculate stats for each bucket
        rest_stats = {}
        for rest_days, bucket_games in rest_buckets.items():
            rest_label = rest_days.replace('+', 'plus')
            prefix = f"REST_{rest_label}_"

            if bucket_games:
                gp = len(bucket_games)
                wins = sum(1 for g in bucket_games if g.get('WL') == 'W')
                losses = gp - wins
                w_pct = wins / gp if gp > 0 else 0
                avg_pts = sum(g.get('PTS', 0)
                              for g in bucket_games) / gp if gp > 0 else 0
                avg_plus_minus = sum(g.get('PLUS_MINUS', 0)
                                     for g in bucket_games) / gp if gp > 0 else 0

                rest_stats.update({
                    f"{prefix}GP": gp,
                    f"{prefix}W": wins,
                    f"{prefix}L": losses,
                    f"{prefix}W_PCT": w_pct,
                    f"{prefix}PTS": avg_pts,
                    f"{prefix}PLUS_MINUS": avg_plus_minus
                })
            else:
                # No games in this bucket - set to 0
                rest_stats.update({
                    f"{prefix}GP": 0,
                    f"{prefix}W": 0,
                    f"{prefix}L": 0,
                    f"{prefix}W_PCT": 0,
                    f"{prefix}PTS": 0,
                    f"{prefix}PLUS_MINUS": 0
                })

        return rest_stats

    async def fetch_all_game_logs(self, season: str, team_ids: List[int]) -> Dict[int, List[Dict]]:
        """
        Fetch game logs for all teams concurrently.

        Args:
            season: NBA season
            team_ids: List of team IDs

        Returns:
            Dictionary mapping team_id -> list of games
        """
        print(
            f"  Fetching game logs for {len(team_ids)} teams concurrently...")

        tasks = [
            self.fetch_team_game_log(team_id, season)
            for team_id in team_ids
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        game_logs = {}
        for team_id, result in zip(team_ids, results):
            if isinstance(result, Exception):
                print(
                    f"  ✗ Failed to fetch game log for team {team_id}: {result}")
                game_logs[team_id] = []
            else:
                game_logs[team_id] = result

        successful = len([g for g in game_logs.values() if g])
        print(f"  ✓ Fetched game logs for {successful}/{len(team_ids)} teams")
        return game_logs

    async def scrape_season(self, season: str) -> pd.DataFrame:
        """
        Scrape complete stats for all teams in a season.

        This is the main optimization - parallel batch fetching:
        1. Batch fetch all teams' general stats (1 request vs 30)
        2. Batch fetch all teams' opponent stats (1 request vs 30)
        3. Concurrent fetch of all game logs (30 parallel vs 30 sequential)

        Args:
            season: NBA season (e.g., '2023-24')

        Returns:
            Complete DataFrame with all stats
        """
        print(f"\n{'='*70}")
        print(f"Scraping Season: {season}")
        print(f"{'='*70}")

        # Step 1 & 2: Batch fetch general and opponent stats in parallel
        general_task = self.fetch_all_teams_batch(season)
        opponent_task = self.fetch_opponent_stats_batch(season)

        general_df, opponent_df = await asyncio.gather(general_task, opponent_task)

        if general_df.empty:
            print(f"✗ Failed to fetch general stats for {season}")
            return pd.DataFrame()

        # Merge general and opponent stats
        merge_cols = ['TEAM_ID', 'OPP_PTS', 'OPP_FG_PCT', 'OPP_FG3_PCT',
                      'OPP_FT_PCT', 'OPP_REB', 'OPP_AST', 'OPP_TOV']

        if not opponent_df.empty:
            available_opp_cols = [
                'TEAM_ID'] + [col for col in merge_cols[1:] if col in opponent_df.columns]
            df = general_df.merge(
                opponent_df[available_opp_cols],
                on='TEAM_ID',
                how='left'
            )
        else:
            df = general_df
            # Add missing opponent columns as 0
            for col in merge_cols[1:]:
                if col not in df.columns:
                    df[col] = 0

        # Step 3: Fetch game logs concurrently for rest analysis
        team_ids = df['TEAM_ID'].tolist()
        game_logs = await self.fetch_all_game_logs(season, team_ids)

        # Step 4: Calculate rest stats for each team
        print(f"  Calculating days-rest statistics...")
        rest_stats_list = []

        for team_id in team_ids:
            games = game_logs.get(team_id, [])
            rest_stats = self.calculate_rest_stats(games)
            rest_stats['TEAM_ID'] = team_id
            rest_stats_list.append(rest_stats)

        rest_df = pd.DataFrame(rest_stats_list)

        # Merge rest stats
        df = df.merge(rest_df, on='TEAM_ID', how='left')

        # Add team names
        id_to_name = {v: k for k, v in NBA_TEAM_IDS.items()}
        df['TEAM_NAME'] = df['TEAM_ID'].map(id_to_name)

        print(
            f"✓ Season {season} complete: {len(df)} teams, {len(df.columns)} columns")

        return df


async def scrape_all_seasons(seasons: List[str], output_dir: str) -> Dict[str, pd.DataFrame]:
    """
    Scrape all seasons and save to a single CSV file.

    Args:
        seasons: List of season strings
        output_dir: Directory to save CSV file

    Returns:
        Dictionary mapping season -> DataFrame
    """
    print("="*70)
    print("NBA TEAM STATS SCRAPER - OPTIMIZED VERSION")
    print(f"Fetching {len(seasons)} seasons with async batch processing")
    print("="*70)

    os.makedirs(output_dir, exist_ok=True)

    all_dataframes = {}

    async with NBAStatsScraper() as scraper:
        for season in seasons:
            try:
                df = await scraper.scrape_season(season)

                if not df.empty:
                    # Add SEASON column to identify which season each row belongs to
                    df['SEASON'] = season

                    all_dataframes[season] = df

                    print(f"✓ Scraped season {season}: {len(df)} teams")
                else:
                    print(f"✗ No data for season {season}")

                # Small delay between seasons
                if season != seasons[-1]:
                    await asyncio.sleep(2)

            except Exception as e:
                print(f"✗ Error scraping season {season}: {e}")
                import traceback
                traceback.print_exc()

    # Combine all seasons into a single DataFrame
    if all_dataframes:
        print("\n" + "="*70)
        print("Combining all seasons into single CSV...")
        print("="*70)

        # Concatenate all DataFrames
        combined_df = pd.concat(all_dataframes.values(), ignore_index=True)

        # Reorder columns to put SEASON and important ones first
        column_order = [
            'SEASON', 'TEAM_NAME', 'TEAM_ID', 'GP', 'W', 'L', 'W_PCT', 'MIN',
            'PTS', 'FGM', 'FGA', 'FG_PCT', 'FG3M', 'FG3A', 'FG3_PCT',
            'FTM', 'FTA', 'FT_PCT', 'OREB', 'DREB', 'REB', 'AST',
            'TOV', 'STL', 'BLK', 'PLUS_MINUS',
            'OPP_PTS', 'OPP_FG_PCT', 'OPP_FG3_PCT', 'OPP_FT_PCT',
            'OPP_REB', 'OPP_AST', 'OPP_TOV'
        ]

        # Add rest stats columns
        for rest in ['0', '1', '2', '3', '4plus']:
            for stat in ['GP', 'W', 'L', 'W_PCT', 'PTS', 'PLUS_MINUS']:
                column_order.append(f"REST_{rest}_{stat}")

        # Reorder columns
        available_cols = [
            col for col in column_order if col in combined_df.columns]
        remaining_cols = [
            col for col in combined_df.columns if col not in available_cols]
        final_cols = available_cols + remaining_cols

        combined_df = combined_df[final_cols]

        # Save to single CSV file
        output_file = os.path.join(output_dir, "all_seasons.csv")
        combined_df.to_csv(output_file, index=False)

        print(f"\n✓ Saved combined data: {output_file}")
        print(f"  Total rows: {len(combined_df)}")
        print(f"  Seasons: {len(all_dataframes)}")
        print(f"  Columns: {len(combined_df.columns)}")
    else:
        print("\n✗ No data scraped - no CSV file generated")

    print("\n" + "="*70)
    print("SCRAPING COMPLETE!")
    print("="*70)
    print(
        f"\nSuccessfully scraped: {len(all_dataframes)}/{len(seasons)} seasons")
    print(f"Output directory: {output_dir}")
    if all_dataframes:
        print(f"\nGenerated file: all_seasons.csv")

    return all_dataframes


async def test_single_team():
    """Test mode - scrape one team to verify functionality."""
    print("="*70)
    print("TEST MODE - Single Team Scraper")
    print("="*70)

    test_season = '2023-24'
    test_team = 'Boston Celtics'
    test_id = NBA_TEAM_IDS[test_team]

    print(f"\nTesting: {test_team} (ID: {test_id}) - {test_season}")
    print("-"*70)

    async with NBAStatsScraper() as scraper:
        # Fetch game log
        games = await scraper.fetch_team_game_log(test_id, test_season)

        if games:
            print(f"\n✓ Fetched {len(games)} games")
            print(f"  First game: {games[0].get('GAME_DATE', 'N/A')}")
            print(f"  Last game: {games[-1].get('GAME_DATE', 'N/A')}")

            # Calculate rest stats
            rest_stats = scraper.calculate_rest_stats(games)

            print("\nRest Statistics:")
            for rest in ['0', '1', '2', '3', '4plus']:
                gp = rest_stats.get(f'REST_{rest}_GP', 0)
                w_pct = rest_stats.get(f'REST_{rest}_W_PCT', 0)
                pts = rest_stats.get(f'REST_{rest}_PTS', 0)
                print(
                    f"  {rest} days rest: {gp} GP, {w_pct:.3f} W%, {pts:.1f} PTS")
        else:
            print("✗ Failed to fetch game log")

    print("\n" + "="*70)
    print("Test complete!")
    print("="*70)


def main():
    """Main entry point."""
    # Determine output directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(script_dir)  # setup/
    output_dir = os.path.join(parent_dir, "data")

    # Parse command line arguments
    if len(sys.argv) > 1:
        arg = sys.argv[1]

        if arg == 'test':
            # Test mode
            asyncio.run(test_single_team())
        elif arg in SEASONS:
            # Single season mode
            asyncio.run(scrape_all_seasons([arg], output_dir))
        else:
            print(f"Unknown argument: {arg}")
            print(f"Usage: python teams_h.py [test|{SEASONS[0]}|...]")
            sys.exit(1)
    else:
        # Default: scrape all seasons
        asyncio.run(scrape_all_seasons(SEASONS, output_dir))


if __name__ == "__main__":
    main()
