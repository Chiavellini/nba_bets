# NBA Clustering-Based Prediction Model

A machine learning system that predicts NBA game outcomes by clustering teams into statistical archetypes and analyzing historical matchup performance.

## How It Works

1. **Feature Extraction** (`feature_engineering.py`)
   - Extracts team statistics from the PostgreSQL database
   - Uses offensive, defensive, and pace metrics from `team_season_stats` table
   - Normalizes features using z-score normalization

2. **Team Clustering** (`clustering.py`)
   - Uses K-Means to classify teams into archetypes (e.g., "Elite Offense", "Defensive Grinder")
   - Determines optimal number of clusters using silhouette score
   - Creates interpretable profiles for each cluster

3. **Matchup Analysis** (`matchup_analyzer.py`)
   - Analyzes historical games from the `games` and `game_stats` tables
   - Calculates average points scored for each cluster matchup
   - Accounts for rest days and other situational factors

4. **Prediction** (`predictor.py`)
   - Given two teams, predicts final score based on cluster matchup history
   - Provides spread, total, and win probability

## Usage

### Train the Model

```python
from models.predictor import GamePredictor

# Initialize and train
predictor = GamePredictor()
predictor.train(n_clusters=5)

# Save model for later use
predictor.save_model('models/nba_predictor.pkl')
```

### Make Predictions

```python
# Load trained model
predictor = GamePredictor(model_path='models/nba_predictor.pkl')

# Predict a game
prediction = predictor.predict_game(
    home_team='LAL',  # Lakers
    away_team='BOS',  # Celtics
    home_rest=1,      # 1 day of rest
    away_rest=2       # 2 days of rest
)

# Print results
predictor.print_prediction(prediction)
```

### Output Example

```
================================================================================
GAME PREDICTION
================================================================================

Boston Celtics @ Los Angeles Lakers
                 BOS     @     LAL

Team Archetypes:
  Home: Elite Offense
  Away: Championship Contender

Predicted Score:
  BOS: 108.5
  LAL: 112.3

Spread: LAL +3.8
Total: 220.8
Home Win Probability: 58.3%

Based on 147 historical matchups

Rest Adjustments:
  Home rest days: 1
  Away rest days: 2
  Home pts adjustment: +0.0
  Away pts adjustment: +1.0
```

## Requirements

```bash
pip install pandas numpy scikit-learn psycopg2-binary python-dotenv
```

## Database Requirements

The model requires these tables in your PostgreSQL database:
- `teams` - Team information
- `team_season_stats` - Aggregated season statistics
- `games` - Game results
- `game_stats` - Per-game team statistics

## Model Files

After training, the following files are created:

- `nba_predictor.pkl` - Trained clustering model
- `nba_predictor_current_clusters.csv` - Current season cluster assignments

## Customization

### Adjust Number of Clusters

```python
predictor.train(n_clusters=6)  # Try 6 clusters instead of 5
```

### Find Optimal Clusters

```python
from models.clustering import find_optimal_clusters
from models.feature_engineering import TeamFeatureExtractor

extractor = TeamFeatureExtractor()
df, features = extractor.get_cluster_features()
scores = find_optimal_clusters(df, features, min_k=3, max_k=8)
```

### Use Specific Seasons

```python
predictor.train(seasons=['2021-22', '2022-23', '2023-24'])
```

## Interpreting Results

### Cluster Archetypes

The model automatically labels clusters based on their statistical profiles:
- **Elite Offense** - High scoring, good shooting percentages
- **Elite Defense** - Low opponent scoring
- **Championship Contender** - High win percentage, balanced stats
- **High Tempo** - Fast pace, high scoring on both ends
- **Defensive Grinder** - Low scoring, slow pace
- **Three-Point Focused** - High 3P%
- **Rebuilding** - Low win percentage

### Prediction Confidence

- More historical matchups = more reliable prediction
- Check `games_analyzed` in prediction output
- Standard deviation shows scoring variance

## Next Steps

Potential improvements:
1. Add home court advantage factor
2. Incorporate player injuries
3. Include recent form (last 10 games)
4. Add venue-specific adjustments
5. Ensemble with other models
