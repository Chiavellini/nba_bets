"""
Feature engineering for team clustering.

Extracts and normalizes team statistics from the database for clustering.
"""

import pandas as pd
import numpy as np
from typing import List, Tuple
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.connection import get_connection


class TeamFeatureExtractor:
    """Extract and prepare features for team clustering."""

    def __init__(self, seasons: List[str] = None):
        """
        Initialize feature extractor.

        Args:
            seasons: List of seasons to include (e.g., ['2022-23', '2023-24'])
                    If None, uses all available seasons
        """
        self.seasons = seasons

    def extract_features(self) -> pd.DataFrame:
        """
        Extract team features from team_season_stats table.

        Returns:
            DataFrame with team_id, season, and feature columns
        """
        with get_connection() as conn:
            query = """
                SELECT
                    tss.team_id,
                    tss.season,
                    t.abbreviation,
                    t.team_name,
                    -- Offensive features
                    tss.pts_avg,
                    tss.fg_pct,
                    tss.fg3_pct,
                    tss.ft_pct,
                    tss.ast_avg,
                    tss.oreb_avg,
                    tss.fgm_avg,
                    tss.fg3m_avg,
                    -- Defensive features
                    tss.opp_pts_avg,
                    tss.opp_fg_pct,
                    tss.opp_fg3_pct,
                    tss.stl_avg,
                    tss.blk_avg,
                    tss.dreb_avg,
                    -- Pace/tempo features
                    tss.tov_avg,
                    tss.opp_tov_avg,
                    tss.reb_avg,
                    -- Efficiency
                    tss.plus_minus,
                    tss.w_pct
                FROM team_season_stats tss
                JOIN teams t ON tss.team_id = t.team_id
            """

            if self.seasons:
                placeholders = ','.join(['%s'] * len(self.seasons))
                query += f" WHERE tss.season IN ({placeholders})"
                df = pd.read_sql(query, conn, params=self.seasons)
            else:
                df = pd.read_sql(query, conn)

        return df

    def normalize_features(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, List[str]]:
        """
        Normalize features for clustering.

        Args:
            df: DataFrame from extract_features()

        Returns:
            Tuple of (normalized DataFrame, list of feature column names)
        """
        # Define feature columns (everything except identifiers)
        feature_cols = [
            'pts_avg', 'fg_pct', 'fg3_pct', 'ft_pct', 'ast_avg', 'oreb_avg',
            'fgm_avg', 'fg3m_avg', 'opp_pts_avg', 'opp_fg_pct', 'opp_fg3_pct',
            'stl_avg', 'blk_avg', 'dreb_avg', 'tov_avg', 'opp_tov_avg',
            'reb_avg', 'plus_minus', 'w_pct'
        ]

        # Keep identifiers
        result = df[['team_id', 'season', 'abbreviation', 'team_name']].copy()

        # Normalize features using z-score normalization
        for col in feature_cols:
            if col in df.columns:
                result[f'{col}_norm'] = (df[col] - df[col].mean()) / df[col].std()

        # Get normalized feature column names
        normalized_cols = [f'{col}_norm' for col in feature_cols if col in df.columns]

        return result, normalized_cols

    def get_cluster_features(self, include_rest_stats: bool = False) -> Tuple[pd.DataFrame, List[str]]:
        """
        Get normalized features ready for clustering.

        Args:
            include_rest_stats: Whether to include rest day statistics

        Returns:
            Tuple of (DataFrame with features, list of feature column names)
        """
        df = self.extract_features()
        normalized_df, feature_cols = self.normalize_features(df)

        print(f"Extracted features for {len(normalized_df)} team-seasons")
        print(f"Seasons: {sorted(normalized_df['season'].unique())}")
        print(f"Features: {len(feature_cols)} normalized features")

        return normalized_df, feature_cols


def get_team_features_by_season(season: str) -> pd.DataFrame:
    """
    Quick utility to get features for a specific season.

    Args:
        season: Season string (e.g., '2023-24')

    Returns:
        DataFrame with team features for that season
    """
    extractor = TeamFeatureExtractor(seasons=[season])
    df, _ = extractor.get_cluster_features()
    return df


if __name__ == '__main__':
    # Test the feature extraction
    print("Testing feature extraction...")
    extractor = TeamFeatureExtractor()
    df, features = extractor.get_cluster_features()

    print(f"\nDataFrame shape: {df.shape}")
    print(f"\nFirst few rows:")
    print(df[['team_name', 'season'] + features[:5]].head())

    print(f"\nFeature statistics:")
    print(df[features].describe())
