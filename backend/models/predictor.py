"""
Main prediction interface for NBA game outcomes.

Combines clustering and matchup analysis to predict game scores and spreads.
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional, Tuple
import sys
import os
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models.feature_engineering import TeamFeatureExtractor
from models.clustering import TeamClusterer
from models.matchup_analyzer import MatchupAnalyzer
from database.connection import get_connection


class GamePredictor:
    """Main predictor for NBA games using cluster-based analysis."""

    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize predictor.

        Args:
            model_path: Path to saved clustering model. If None, will train new model.
        """
        self.clusterer = None
        self.matchup_analyzer = None
        self.current_season_clusters = None

        if model_path and os.path.exists(model_path):
            self.load_model(model_path)

    def train(self, seasons: Optional[list] = None, n_clusters: Optional[int] = None):
        """
        Train the clustering model and matchup analyzer.

        Args:
            seasons: List of seasons to train on. If None, uses all available.
            n_clusters: Number of clusters to create. If None, reads from env N_CLUSTERS (default 5)
        """
        # Get n_clusters from environment if not specified
        if n_clusters is None:
            n_clusters = int(os.getenv('N_CLUSTERS', '5'))
        print("="*80)
        print("TRAINING PREDICTION MODEL")
        print("="*80)

        # Step 1: Extract features
        print("\n1. Extracting team features...")
        extractor = TeamFeatureExtractor(seasons=seasons)
        df, feature_cols = extractor.get_cluster_features()

        # Step 2: Cluster teams
        print("\n2. Clustering teams...")
        self.clusterer = TeamClusterer(n_clusters=n_clusters)
        clustered_df = self.clusterer.fit(df, feature_cols)
        self.clusterer.print_cluster_summary()

        # Step 3: Analyze matchups
        print("\n3. Analyzing matchups...")
        self.matchup_analyzer = MatchupAnalyzer(clustered_df)
        self.matchup_analyzer.analyze_matchups()
        self.matchup_analyzer.print_matchup_matrix(self.clusterer.cluster_profiles)

        # Step 4: Save current season clusters for predictions
        latest_season = clustered_df['season'].max()
        self.current_season_clusters = clustered_df[
            clustered_df['season'] == latest_season
        ][['team_id', 'cluster', 'abbreviation', 'team_name']]

        print(f"\n4. Saved cluster assignments for {latest_season} season")
        print(f"\nModel training complete!")

    def predict_game(self, home_team: str, away_team: str,
                    home_rest: Optional[int] = None,
                    away_rest: Optional[int] = None,
                    season: Optional[str] = None) -> Dict:
        """
        Predict outcome of a game.

        Args:
            home_team: Home team abbreviation (e.g., 'LAL') or team_id
            away_team: Away team abbreviation (e.g., 'BOS') or team_id
            home_rest: Days of rest for home team
            away_rest: Days of rest for away team
            season: Season to use for clustering (defaults to latest)

        Returns:
            Dictionary with prediction results
        """
        if self.clusterer is None or self.matchup_analyzer is None:
            raise ValueError("Model not trained. Call train() first.")

        # Get team IDs and clusters
        home_cluster, home_info = self._get_team_cluster(home_team, season)
        away_cluster, away_info = self._get_team_cluster(away_team, season)

        if home_cluster is None or away_cluster is None:
            return {
                'error': 'Team not found or no cluster assignment',
                'home_team': home_team,
                'away_team': away_team
            }

        # Get matchup prediction
        prediction = self.matchup_analyzer.get_matchup_prediction(
            home_cluster, away_cluster, home_rest, away_rest
        )

        # Add team info
        prediction['home_team'] = home_info['team_name']
        prediction['home_abbreviation'] = home_info['abbreviation']
        prediction['home_archetype'] = self.clusterer.cluster_profiles[home_cluster]['archetype']

        prediction['away_team'] = away_info['team_name']
        prediction['away_abbreviation'] = away_info['abbreviation']
        prediction['away_archetype'] = self.clusterer.cluster_profiles[away_cluster]['archetype']

        # Apply rest adjustments if provided
        if 'rest_adjustment' in prediction:
            adj = prediction['rest_adjustment']
            prediction['predicted_home_pts'] += adj['home_pts_adjustment']
            prediction['predicted_away_pts'] += adj['away_pts_adjustment']
            prediction['predicted_total_pts'] = (
                prediction['predicted_home_pts'] + prediction['predicted_away_pts']
            )
            prediction['predicted_spread'] = (
                prediction['predicted_home_pts'] - prediction['predicted_away_pts']
            )

        return prediction

    def _get_team_cluster(self, team_identifier: str, season: Optional[str] = None) -> Tuple[Optional[int], Optional[Dict]]:
        """
        Get cluster assignment for a team.

        Args:
            team_identifier: Team abbreviation or team_id
            season: Season to look up (defaults to current)

        Returns:
            Tuple of (cluster_id, team_info dict)
        """
        if self.current_season_clusters is None:
            return None, None

        # Try to find by abbreviation first
        team = self.current_season_clusters[
            self.current_season_clusters['abbreviation'].str.upper() == team_identifier.upper()
        ]

        # If not found, try by team_id
        if len(team) == 0:
            try:
                team_id = int(team_identifier)
                team = self.current_season_clusters[
                    self.current_season_clusters['team_id'] == team_id
                ]
            except (ValueError, TypeError):
                return None, None

        if len(team) == 0:
            return None, None

        team = team.iloc[0]
        return int(team['cluster']), {
            'team_id': int(team['team_id']),
            'team_name': team['team_name'],
            'abbreviation': team['abbreviation']
        }

    def save_model(self, filepath: str):
        """Save trained model to disk."""
        if self.clusterer is None:
            raise ValueError("No model to save. Train first.")

        # Save clusterer
        self.clusterer.save(filepath)

        # Save current season clusters
        cluster_path = filepath.replace('.pkl', '_current_clusters.csv')
        self.current_season_clusters.to_csv(cluster_path, index=False)
        print(f"Current season clusters saved to {cluster_path}")

    def load_model(self, filepath: str):
        """Load trained model from disk."""
        self.clusterer = TeamClusterer.load(filepath)

        # Load current season clusters
        cluster_path = filepath.replace('.pkl', '_current_clusters.csv')
        if os.path.exists(cluster_path):
            self.current_season_clusters = pd.read_csv(cluster_path)
            print(f"Loaded current season clusters from {cluster_path}")

        # Rebuild matchup analyzer
        extractor = TeamFeatureExtractor()
        df, _ = extractor.get_cluster_features()
        clusters = self.clusterer.predict(df)
        df['cluster'] = clusters

        self.matchup_analyzer = MatchupAnalyzer(df)
        self.matchup_analyzer.analyze_matchups()

        print("Model loaded successfully")

    def print_prediction(self, prediction: Dict):
        """Pretty print a prediction."""
        print("\n" + "="*80)
        print("GAME PREDICTION")
        print("="*80)

        if 'error' in prediction:
            print(f"\nError: {prediction['error']}")
            return

        print(f"\n{prediction['away_team']} @ {prediction['home_team']}")
        print(f"{prediction['away_abbreviation']:>20s}     @     {prediction['home_abbreviation']}")
        print(f"\nTeam Archetypes:")
        print(f"  Home: {prediction['home_archetype']}")
        print(f"  Away: {prediction['away_archetype']}")
        print(f"\nPredicted Score:")
        print(f"  {prediction['away_abbreviation']}: {prediction['predicted_away_pts']:.1f}")
        print(f"  {prediction['home_abbreviation']}: {prediction['predicted_home_pts']:.1f}")
        print(f"\nSpread: {prediction['home_abbreviation']} {prediction['predicted_spread']:+.1f}")
        print(f"Total: {prediction['predicted_total_pts']:.1f}")
        print(f"Home Win Probability: {prediction['home_win_probability']*100:.1f}%")
        print(f"\nBased on {prediction['games_analyzed']} historical matchups")

        if 'rest_adjustment' in prediction:
            adj = prediction['rest_adjustment']
            print(f"\nRest Adjustments:")
            print(f"  Home rest days: {adj['home_rest_days']}")
            print(f"  Away rest days: {adj['away_rest_days']}")
            print(f"  Home pts adjustment: {adj['home_pts_adjustment']:+.1f}")
            print(f"  Away pts adjustment: {adj['away_pts_adjustment']:+.1f}")


if __name__ == '__main__':
    # Example usage
    print("NBA Game Predictor - Example Usage\n")

    # Train model (reads N_CLUSTERS from environment)
    predictor = GamePredictor()
    predictor.train()

    # Save model
    model_path = 'models/nba_predictor.pkl'
    os.makedirs(os.path.dirname(model_path), exist_ok=True)
    predictor.save_model(model_path)

    # Make some predictions
    print("\n" + "="*80)
    print("EXAMPLE PREDICTIONS")
    print("="*80)

    # Example 1: Lakers vs Celtics
    prediction = predictor.predict_game('LAL', 'BOS', home_rest=1, away_rest=2)
    predictor.print_prediction(prediction)

    # Example 2: Warriors vs Nets
    prediction = predictor.predict_game('GSW', 'BKN', home_rest=0, away_rest=1)
    predictor.print_prediction(prediction)
