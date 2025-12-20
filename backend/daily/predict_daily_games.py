"""
Daily game predictions using clustering model.

Uses existing CSVs:
- nba_team_stats_2025-26.csv: Current season team statistics
- sportsbook_*.csv: Upcoming game matchups

Outputs:
- predictions_*.csv: Predicted points per team per matchup
"""

import pandas as pd
import numpy as np
import pickle
from pathlib import Path
from datetime import datetime
import glob


def load_current_team_stats(csv_path: str) -> pd.DataFrame:
    """
    Load current season team statistics.

    Args:
        csv_path: Path to nba_team_stats CSV file

    Returns:
        DataFrame with team stats
    """
    df = pd.read_csv(csv_path)
    print(f"Loaded {len(df)} teams from {csv_path}")
    return df


def classify_current_teams(model_path: str, team_stats_df: pd.DataFrame) -> pd.DataFrame:
    """
    Classify current season teams using the trained clustering model.

    Args:
        model_path: Path to trained model pickle file
        team_stats_df: DataFrame with current team stats

    Returns:
        DataFrame with team classifications and cluster info
    """
    # Load model
    with open(model_path, 'rb') as f:
        model_data = pickle.load(f)

    clusterer = model_data['model']
    feature_cols = model_data['feature_cols']
    cluster_profiles = model_data['cluster_profiles']

    # Prepare features matching training format
    features = []
    for _, row in team_stats_df.iterrows():
        # Normalize features (simple z-score based on current stats)
        feature_dict = {
            'team_name': row['TEAM_NAME'],
            'pts_avg': row['PTS'],
            'fg_pct': row['FG_PCT'],
            'fg3_pct': row['FG3_PCT'],
            'ft_pct': row['FT_PCT'],
            'ast_avg': row['AST'],
            'oreb_avg': row['OREB'],
            'fgm_avg': row['FGM'],
            'fg3m_avg': row['FG3M'],
            'opp_pts_avg': row['OPP_PTS'],
            'opp_fg_pct': row['OPP_FG_PCT'],
            'opp_fg3_pct': row['OPP_FG3_PCT'],
            'stl_avg': row['STL'],
            'blk_avg': row['BLK'],
            'dreb_avg': row['DREB'],
            'tov_avg': row['TOV'],
            'opp_tov_avg': row['OPP_TOV'],
            'reb_avg': row['REB'],
            'plus_minus': row['PLUS_MINUS'],
            'w_pct': row['W_PCT']
        }
        features.append(feature_dict)

    features_df = pd.DataFrame(features)

    # Normalize (z-score)
    stats_cols = [col for col in features_df.columns if col != 'team_name']
    for col in stats_cols:
        mean = features_df[col].mean()
        std = features_df[col].std()
        features_df[f'{col}_norm'] = (features_df[col] - mean) / std if std > 0 else 0

    # Get normalized columns in same order as training
    X = features_df[[col for col in feature_cols if col in features_df.columns]].values

    # Predict clusters
    clusters = clusterer.predict(X)

    # Build result dataframe
    result = features_df[['team_name', 'pts_avg', 'opp_pts_avg', 'w_pct']].copy()
    result['cluster'] = clusters
    result['archetype'] = [cluster_profiles[c]['archetype'] for c in clusters]

    # Add average points per cluster
    result['cluster_avg_pts'] = [cluster_profiles[c]['avg_pts'] for c in clusters]
    result['cluster_avg_opp_pts'] = [cluster_profiles[c]['avg_opp_pts'] for c in clusters]

    return result


def load_sportsbook_games(csv_path: str) -> pd.DataFrame:
    """
    Load upcoming games from sportsbook CSV.

    Args:
        csv_path: Path to sportsbook CSV file

    Returns:
        DataFrame with unique games
    """
    df = pd.read_csv(csv_path)

    # Get unique games (each game appears multiple times for different markets)
    games = df[['event_id', 'home_team', 'away_team', 'commence_time']].drop_duplicates()

    print(f"Found {len(games)} upcoming games from {csv_path}")
    return games


def predict_all_games(games_df: pd.DataFrame,
                     team_classifications: pd.DataFrame) -> pd.DataFrame:
    """
    Predict scores for all upcoming games based on cluster average points.

    Args:
        games_df: DataFrame with upcoming games
        team_classifications: DataFrame with team clusters and avg points

    Returns:
        DataFrame with predictions
    """
    predictions = []

    # Create lookup dict
    team_info = {}
    for _, row in team_classifications.iterrows():
        team_info[row['team_name']] = {
            'cluster': row['cluster'],
            'archetype': row['archetype'],
            'avg_pts': row['cluster_avg_pts'],
            'avg_opp_pts': row['cluster_avg_opp_pts']
        }

    for _, game in games_df.iterrows():
        home_team = game['home_team']
        away_team = game['away_team']

        home_info = team_info.get(home_team)
        away_info = team_info.get(away_team)

        if not home_info or not away_info:
            print(f"Warning: Missing team data for {home_team} vs {away_team}")
            continue

        # Simple prediction: use cluster average points
        # Home team scores their cluster's avg, adjusted slightly for home advantage
        home_pts = home_info['avg_pts'] + 2.5  # Home court advantage
        away_pts = away_info['avg_pts']

        predictions.append({
            'event_id': game['event_id'],
            'commence_time': game['commence_time'],
            'home_team': home_team,
            'away_team': away_team,
            'home_cluster': home_info['cluster'],
            'away_cluster': away_info['cluster'],
            'home_archetype': home_info['archetype'],
            'away_archetype': away_info['archetype'],
            'predicted_home_pts': round(home_pts, 1),
            'predicted_away_pts': round(away_pts, 1),
            'predicted_spread': round(home_pts - away_pts, 1),
            'predicted_total': round(home_pts + away_pts, 1)
        })

    return pd.DataFrame(predictions)


def main():
    """Main execution function."""
    print("="*80)
    print("DAILY NBA GAME PREDICTIONS")
    print("="*80)

    # Paths
    data_dir = Path(__file__).parent / 'data'
    odds_dir = Path(__file__).parent.parent / 'odds'
    model_path = Path(__file__).parent.parent / 'models' / 'nba_predictor.pkl'

    # Create odds directory if it doesn't exist
    odds_dir.mkdir(exist_ok=True)

    # Find latest files
    team_stats_file = data_dir / 'nba_team_stats_2025-26.csv'
    sportsbook_files = sorted(glob.glob(str(data_dir / 'sportsbook_*.csv')))

    if not sportsbook_files:
        print("Error: No sportsbook files found")
        return

    latest_sportsbook = sportsbook_files[-1]

    print(f"\nUsing:")
    print(f"  Team stats: {team_stats_file}")
    print(f"  Sportsbook: {latest_sportsbook}")
    print(f"  Model: {model_path}")

    # Check model exists
    print(f"\n1. Checking for trained model...")
    if not model_path.exists():
        print(f"Error: Model not found at {model_path}")
        print("Please train the model first")
        return

    # Load current team stats
    print(f"\n2. Loading current season team statistics...")
    team_stats = load_current_team_stats(str(team_stats_file))

    # Classify current teams
    print(f"\n3. Classifying current season teams...")
    team_classifications = classify_current_teams(str(model_path), team_stats)

    print("\nTeam Classifications:")
    print(team_classifications.sort_values('w_pct', ascending=False).to_string(index=False))

    # Load upcoming games
    print(f"\n4. Loading upcoming games...")
    upcoming_games = load_sportsbook_games(latest_sportsbook)

    # Generate predictions
    print(f"\n5. Generating predictions...")
    predictions = predict_all_games(upcoming_games, team_classifications)

    if len(predictions) == 0:
        print("No predictions generated")
        return

    # Delete old predictions in odds directory
    print(f"\n6. Cleaning old predictions...")
    for old_file in odds_dir.glob('predictions_*.csv'):
        old_file.unlink()
        print(f"  Deleted: {old_file.name}")

    # Delete old current clusters in odds directory
    for old_file in odds_dir.glob('nba_predictor_current_clusters.csv'):
        old_file.unlink()
        print(f"  Deleted: {old_file.name}")

    # Save predictions to odds directory
    output_file = odds_dir / f'predictions_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    predictions.to_csv(output_file, index=False)
    print(f"\nSaved predictions to: {output_file}")

    # Save current team classifications to odds directory
    clusters_file = odds_dir / 'nba_predictor_current_clusters.csv'
    team_classifications.to_csv(clusters_file, index=False)
    print(f"Saved current clusters to: {clusters_file}")

    # Print predictions
    print("\n" + "="*80)
    print("GAME PREDICTIONS")
    print("="*80)

    for _, pred in predictions.iterrows():
        print(f"\n{pred['away_team']} @ {pred['home_team']}")
        print(f"  Time: {pred['commence_time']}")
        print(f"  Archetypes: {pred['away_archetype']} vs {pred['home_archetype']}")
        print(f"  Predicted Score: {pred['away_team'][:15]:15s} {pred['predicted_away_pts']:.1f}")
        print(f"                   {pred['home_team'][:15]:15s} {pred['predicted_home_pts']:.1f}")
        print(f"  Spread: {pred['home_team'][:15]:15s} {pred['predicted_spread']:+.1f}")
        print(f"  Total: {pred['predicted_total']:.1f}")


if __name__ == '__main__':
    main()
