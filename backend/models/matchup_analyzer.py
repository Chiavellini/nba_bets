"""
Matchup analysis between team clusters.

Analyzes historical game data to determine how different team archetypes
perform against each other.
"""

import pandas as pd
import numpy as np
from typing import Dict, Tuple, Optional
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.connection import get_connection


class MatchupAnalyzer:
    """Analyze historical matchups between team clusters."""

    def __init__(self, clustered_teams: pd.DataFrame):
        """
        Initialize matchup analyzer.

        Args:
            clustered_teams: DataFrame with team_id, season, and cluster columns
        """
        self.clustered_teams = clustered_teams
        self.matchup_stats = None

    def analyze_matchups(self) -> pd.DataFrame:
        """
        Analyze all historical matchups between clusters.

        Returns:
            DataFrame with matchup statistics
        """
        print("Analyzing historical matchups...")

        # Get all game data with stats
        with get_connection() as conn:
            query = """
                SELECT
                    g.game_id,
                    g.game_date,
                    g.season,
                    g.home_team_id,
                    g.away_team_id,
                    g.home_team_wins,
                    gs_home.pts as home_pts,
                    gs_away.pts as away_pts,
                    gs_home.fg_pct as home_fg_pct,
                    gs_away.fg_pct as away_fg_pct,
                    gs_home.fg3_pct as home_fg3_pct,
                    gs_away.fg3_pct as away_fg3_pct,
                    gs_home.rest_days as home_rest,
                    gs_away.rest_days as away_rest
                FROM games g
                JOIN game_stats gs_home ON g.game_id = gs_home.game_id AND g.home_team_id = gs_home.team_id
                JOIN game_stats gs_away ON g.game_id = gs_away.game_id AND g.away_team_id = gs_away.team_id
                WHERE gs_home.pts IS NOT NULL
                  AND gs_away.pts IS NOT NULL
            """
            games_df = pd.read_sql(query, conn)

        print(f"Loaded {len(games_df)} games")

        # Convert season from integer (e.g., 2014) to format (e.g., "2014-15")
        # The games table uses the start year, so 2014 becomes 2014-15
        games_df['season'] = games_df['season'].apply(
            lambda x: f"{x}-{str(x+1)[-2:]}" if pd.notna(x) else x
        )

        clustered_teams_copy = self.clustered_teams.copy()
        clustered_teams_copy['season'] = clustered_teams_copy['season'].astype(str)

        # Merge cluster assignments for home teams
        games_df = games_df.merge(
            clustered_teams_copy[['team_id', 'season', 'cluster']],
            left_on=['home_team_id', 'season'],
            right_on=['team_id', 'season'],
            how='inner'
        ).rename(columns={'cluster': 'home_cluster'})

        # Merge cluster assignments for away teams
        games_df = games_df.merge(
            clustered_teams_copy[['team_id', 'season', 'cluster']],
            left_on=['away_team_id', 'season'],
            right_on=['team_id', 'season'],
            how='inner',
            suffixes=('_home', '_away')
        ).rename(columns={'cluster': 'away_cluster'})

        print(f"{len(games_df)} games with cluster assignments")

        # Calculate matchup statistics
        self.matchup_stats = self._calculate_matchup_stats(games_df)

        return self.matchup_stats

    def _calculate_matchup_stats(self, games_df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate statistics for each cluster matchup.

        Args:
            games_df: DataFrame with games and cluster assignments

        Returns:
            DataFrame with matchup statistics
        """
        matchup_stats = []

        # Get all unique cluster pairs
        clusters = sorted(self.clustered_teams['cluster'].unique())

        for home_cluster in clusters:
            for away_cluster in clusters:
                # Filter games for this matchup
                matchup_games = games_df[
                    (games_df['home_cluster'] == home_cluster) &
                    (games_df['away_cluster'] == away_cluster)
                ]

                if len(matchup_games) == 0:
                    continue

                # Calculate statistics
                stats = {
                    'home_cluster': home_cluster,
                    'away_cluster': away_cluster,
                    'games': len(matchup_games),
                    'home_wins': matchup_games['home_team_wins'].sum(),
                    'away_wins': (~matchup_games['home_team_wins']).sum(),
                    'home_win_pct': matchup_games['home_team_wins'].mean(),
                    'avg_home_pts': matchup_games['home_pts'].mean(),
                    'avg_away_pts': matchup_games['away_pts'].mean(),
                    'avg_total_pts': (matchup_games['home_pts'] + matchup_games['away_pts']).mean(),
                    'std_home_pts': matchup_games['home_pts'].std(),
                    'std_away_pts': matchup_games['away_pts'].std(),
                    'avg_home_fg_pct': matchup_games['home_fg_pct'].mean(),
                    'avg_away_fg_pct': matchup_games['away_fg_pct'].mean(),
                }

                # Rest day impact (if rest data available)
                if 'home_rest' in matchup_games.columns:
                    stats['avg_home_rest'] = matchup_games['home_rest'].mean()
                    stats['avg_away_rest'] = matchup_games['away_rest'].mean()

                matchup_stats.append(stats)

        return pd.DataFrame(matchup_stats)

    def get_matchup_prediction(self, home_cluster: int, away_cluster: int,
                              home_rest: Optional[int] = None,
                              away_rest: Optional[int] = None) -> Dict:
        """
        Get prediction for a specific matchup.

        Args:
            home_cluster: Home team's cluster ID
            away_cluster: Away team's cluster ID
            home_rest: Home team's rest days (optional)
            away_rest: Away team's rest days (optional)

        Returns:
            Dictionary with prediction statistics
        """
        if self.matchup_stats is None:
            raise ValueError("Run analyze_matchups() first")

        # Find matchup stats
        matchup = self.matchup_stats[
            (self.matchup_stats['home_cluster'] == home_cluster) &
            (self.matchup_stats['away_cluster'] == away_cluster)
        ]

        if len(matchup) == 0:
            return {
                'error': f'No historical data for matchup: Cluster {home_cluster} vs Cluster {away_cluster}',
                'games_analyzed': 0
            }

        matchup = matchup.iloc[0]

        prediction = {
            'home_cluster': int(home_cluster),
            'away_cluster': int(away_cluster),
            'games_analyzed': int(matchup['games']),
            'predicted_home_pts': float(matchup['avg_home_pts']),
            'predicted_away_pts': float(matchup['avg_away_pts']),
            'predicted_total_pts': float(matchup['avg_total_pts']),
            'predicted_spread': float(matchup['avg_home_pts'] - matchup['avg_away_pts']),
            'home_win_probability': float(matchup['home_win_pct']),
            'std_home_pts': float(matchup['std_home_pts']),
            'std_away_pts': float(matchup['std_away_pts']),
        }

        # Adjust for rest days if provided
        if home_rest is not None or away_rest is not None:
            prediction['rest_adjustment'] = self._adjust_for_rest(
                home_cluster, away_cluster, home_rest, away_rest
            )

        return prediction

    def _adjust_for_rest(self, home_cluster: int, away_cluster: int,
                        home_rest: Optional[int], away_rest: Optional[int]) -> Dict:
        """
        Adjust predictions based on rest days.

        Args:
            home_cluster: Home team cluster
            away_cluster: Away team cluster
            home_rest: Home team rest days
            away_rest: Away team rest days

        Returns:
            Dictionary with rest adjustments
        """
        # Simplified rest adjustment
        # You could make this more sophisticated by analyzing rest patterns per cluster
        adjustments = {
            'home_rest_days': home_rest,
            'away_rest_days': away_rest,
            'home_pts_adjustment': 0.0,
            'away_pts_adjustment': 0.0
        }

        # Basic rest impact: 0 days rest = -2 pts, 3+ days = +1 pt
        if home_rest is not None:
            if home_rest == 0:
                adjustments['home_pts_adjustment'] = -2.0
            elif home_rest >= 3:
                adjustments['home_pts_adjustment'] = 1.0

        if away_rest is not None:
            if away_rest == 0:
                adjustments['away_pts_adjustment'] = -2.0
            elif away_rest >= 3:
                adjustments['away_pts_adjustment'] = 1.0

        return adjustments

    def print_matchup_matrix(self, cluster_profiles: Dict):
        """
        Print matchup matrix showing avg points for each cluster matchup.

        Args:
            cluster_profiles: Dictionary of cluster profiles from clustering model
        """
        if self.matchup_stats is None:
            raise ValueError("Run analyze_matchups() first")

        clusters = sorted(self.matchup_stats['home_cluster'].unique())

        print("\n" + "="*100)
        print("MATCHUP MATRIX - Average Home Team Points")
        print("="*100)
        print(f"\n{'Home Cluster':<20s}", end='')
        for away_cluster in clusters:
            archetype = cluster_profiles[away_cluster]['archetype'][:12]
            print(f"{archetype:>12s}", end='')
        print()
        print("-"*100)

        for home_cluster in clusters:
            home_archetype = cluster_profiles[home_cluster]['archetype']
            print(f"{home_archetype:<20s}", end='')

            for away_cluster in clusters:
                matchup = self.matchup_stats[
                    (self.matchup_stats['home_cluster'] == home_cluster) &
                    (self.matchup_stats['away_cluster'] == away_cluster)
                ]

                if len(matchup) > 0:
                    pts = matchup.iloc[0]['avg_home_pts']
                    print(f"{pts:>12.1f}", end='')
                else:
                    print(f"{'N/A':>12s}", end='')
            print()


if __name__ == '__main__':
    # Test matchup analysis
    print("Testing matchup analysis...")

    # This requires clustered teams from clustering.py
    # For standalone testing, you'd need to run clustering first
    print("Note: Run clustering.py first to generate clustered teams")
    print("Then use this module to analyze matchups")
