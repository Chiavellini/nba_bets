"""
K-Means clustering for NBA team classification.

Clusters teams based on statistical profiles to identify archetypes
(e.g., offensive powerhouse, defensive specialist, balanced, etc.)
"""

import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from typing import Dict, List, Optional
import pickle
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models.feature_engineering import TeamFeatureExtractor


class TeamClusterer:
    """Clusters teams into archetypes based on statistical profiles."""

    def __init__(self, n_clusters: int = 5, random_state: int = 42):
        """
        Initialize clusterer.

        Args:
            n_clusters: Number of team archetypes to identify
            random_state: Random seed for reproducibility
        """
        self.n_clusters = n_clusters
        self.random_state = random_state
        self.model = None
        self.feature_cols = None
        self.cluster_profiles = None

    def fit(self, df: pd.DataFrame, feature_cols: List[str]):
        """
        Fit K-means clustering model.

        Args:
            df: DataFrame with normalized features
            feature_cols: List of feature column names to use
        """
        self.feature_cols = feature_cols
        X = df[feature_cols].values

        print(f"Fitting K-means with {self.n_clusters} clusters...")
        self.model = KMeans(
            n_clusters=self.n_clusters,
            random_state=self.random_state,
            n_init=20,
            max_iter=500
        )
        self.model.fit(X)

        # Calculate silhouette score
        silhouette = silhouette_score(X, self.model.labels_)
        print(f"Silhouette score: {silhouette:.3f}")

        # Assign clusters
        df['cluster'] = self.model.labels_

        # Create cluster profiles
        self._create_cluster_profiles(df)

        return df

    def _create_cluster_profiles(self, df: pd.DataFrame):
        """
        Create human-readable profiles for each cluster.

        Args:
            df: DataFrame with cluster assignments
        """
        # Get original (non-normalized) stats for interpretation
        extractor = TeamFeatureExtractor()
        original_df = extractor.extract_features()

        # Merge cluster assignments
        merged = original_df.merge(
            df[['team_id', 'season', 'cluster']],
            on=['team_id', 'season']
        )

        # Calculate cluster statistics
        self.cluster_profiles = {}

        for cluster_id in range(self.n_clusters):
            cluster_data = merged[merged['cluster'] == cluster_id]

            profile = {
                'cluster_id': cluster_id,
                'team_count': len(cluster_data),
                'avg_pts': cluster_data['pts_avg'].mean(),
                'avg_opp_pts': cluster_data['opp_pts_avg'].mean(),
                'avg_fg_pct': cluster_data['fg_pct'].mean(),
                'avg_fg3_pct': cluster_data['fg3_pct'].mean(),
                'avg_ast': cluster_data['ast_avg'].mean(),
                'avg_reb': cluster_data['reb_avg'].mean(),
                'avg_stl': cluster_data['stl_avg'].mean(),
                'avg_blk': cluster_data['blk_avg'].mean(),
                'avg_plus_minus': cluster_data['plus_minus'].mean(),
                'avg_w_pct': cluster_data['w_pct'].mean(),
                'example_teams': cluster_data.groupby('team_name')['season'].count()
                    .nlargest(5).to_dict()
            }

            # Determine cluster archetype
            profile['archetype'] = self._determine_archetype(profile)

            self.cluster_profiles[cluster_id] = profile

    def _determine_archetype(self, profile: Dict) -> str:
        """
        Determine team archetype based on cluster profile.

        Args:
            profile: Cluster profile dictionary

        Returns:
            Human-readable archetype name
        """
        pts = profile['avg_pts']
        opp_pts = profile['avg_opp_pts']
        fg3_pct = profile['avg_fg3_pct']
        plus_minus = profile['avg_plus_minus']
        w_pct = profile['avg_w_pct']

        # Simple archetype classification logic
        if w_pct > 0.6:
            if pts > 112:
                return "Elite Offense"
            elif opp_pts < 105:
                return "Elite Defense"
            else:
                return "Championship Contender"
        elif w_pct < 0.4:
            return "Rebuilding"
        else:
            if pts > 110 and opp_pts > 110:
                return "High Tempo"
            elif pts < 105 and opp_pts < 105:
                return "Defensive Grinder"
            elif fg3_pct > 0.37:
                return "Three-Point Focused"
            else:
                return "Balanced"

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """
        Predict cluster assignments for new data.

        Args:
            df: DataFrame with normalized features

        Returns:
            Array of cluster assignments
        """
        if self.model is None:
            raise ValueError("Model not fitted. Call fit() first.")

        X = df[self.feature_cols].values
        return self.model.predict(X)

    def print_cluster_summary(self):
        """Print summary of cluster profiles."""
        if self.cluster_profiles is None:
            raise ValueError("No cluster profiles. Call fit() first.")

        print("\n" + "="*80)
        print("CLUSTER PROFILES")
        print("="*80)

        for cluster_id, profile in self.cluster_profiles.items():
            print(f"\nCluster {cluster_id}: {profile['archetype']}")
            print(f"  Teams: {profile['team_count']}")
            print(f"  Avg Points: {profile['avg_pts']:.1f}")
            print(f"  Avg Opp Points: {profile['avg_opp_pts']:.1f}")
            print(f"  Avg +/-: {profile['avg_plus_minus']:.1f}")
            print(f"  Avg Win %: {profile['avg_w_pct']:.3f}")
            print(f"  Avg FG%: {profile['avg_fg_pct']:.3f}")
            print(f"  Avg 3P%: {profile['avg_fg3_pct']:.3f}")
            print(f"  Example teams: {list(profile['example_teams'].keys())[:3]}")

    def save(self, filepath: str):
        """Save model to disk."""
        model_data = {
            'model': self.model,
            'feature_cols': self.feature_cols,
            'cluster_profiles': self.cluster_profiles,
            'n_clusters': self.n_clusters
        }
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
        print(f"Model saved to {filepath}")

    @classmethod
    def load(cls, filepath: str) -> 'TeamClusterer':
        """Load model from disk."""
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)

        clusterer = cls(n_clusters=model_data['n_clusters'])
        clusterer.model = model_data['model']
        clusterer.feature_cols = model_data['feature_cols']
        clusterer.cluster_profiles = model_data['cluster_profiles']

        print(f"Model loaded from {filepath}")
        return clusterer


def find_optimal_clusters(df: pd.DataFrame, feature_cols: List[str],
                         min_k: int = 3, max_k: int = 8) -> Dict[int, float]:
    """
    Find optimal number of clusters using silhouette score.

    Args:
        df: DataFrame with features
        feature_cols: List of feature columns
        min_k: Minimum number of clusters to try
        max_k: Maximum number of clusters to try

    Returns:
        Dictionary mapping k to silhouette score
    """
    X = df[feature_cols].values
    scores = {}

    print("Finding optimal number of clusters...")
    for k in range(min_k, max_k + 1):
        kmeans = KMeans(n_clusters=k, random_state=42, n_init=20)
        labels = kmeans.fit_predict(X)
        score = silhouette_score(X, labels)
        scores[k] = score
        print(f"  k={k}: silhouette={score:.3f}")

    best_k = max(scores, key=scores.get)
    print(f"\nBest k: {best_k} (score: {scores[best_k]:.3f})")

    return scores


if __name__ == '__main__':
    # Test clustering
    print("Testing team clustering...")

    # Extract features
    extractor = TeamFeatureExtractor()
    df, feature_cols = extractor.get_cluster_features()

    # Find optimal k
    scores = find_optimal_clusters(df, feature_cols)

    # Fit with best k
    best_k = max(scores, key=scores.get)
    clusterer = TeamClusterer(n_clusters=best_k)
    df_clustered = clusterer.fit(df, feature_cols)

    # Print summary
    clusterer.print_cluster_summary()

    # Show some example cluster assignments
    print("\n" + "="*80)
    print("EXAMPLE CLUSTER ASSIGNMENTS (2023-24 season)")
    print("="*80)
    recent = df_clustered[df_clustered['season'] == '2023-24'].sort_values('team_name')
    if len(recent) > 0:
        for _, row in recent.iterrows():
            cluster_name = clusterer.cluster_profiles[row['cluster']]['archetype']
            print(f"{row['team_name']:25s} -> Cluster {row['cluster']}: {cluster_name}")
