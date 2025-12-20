"""
Betting Value Analysis - Compare predictions vs sportsbook odds.

Analyzes betting value by comparing our model predictions with sportsbook odds
to identify favorable betting opportunities.
"""

import pandas as pd
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt
from pathlib import Path
import glob
from datetime import datetime


def american_to_decimal(american_odds):
    """Convert American odds to decimal odds."""
    if american_odds > 0:
        return (american_odds / 100) + 1
    else:
        return (100 / abs(american_odds)) + 1


def decimal_to_probability(decimal_odds):
    """Convert decimal odds to implied probability."""
    return 1 / decimal_odds


def load_predictions(odds_dir):
    """Load latest predictions CSV."""
    pred_files = sorted(glob.glob(str(odds_dir / 'predictions_*.csv')))
    if not pred_files:
        raise FileNotFoundError("No predictions file found")

    latest_pred = pred_files[-1]
    print(f"Loading predictions from: {latest_pred}")
    return pd.read_csv(latest_pred)


def load_sportsbook_odds(data_dir):
    """Load latest sportsbook CSV and process odds."""
    sb_files = sorted(glob.glob(str(data_dir / 'sportsbook_*.csv')))
    if not sb_files:
        raise FileNotFoundError("No sportsbook file found")

    latest_sb = sb_files[-1]
    print(f"Loading sportsbook from: {latest_sb}")
    df = pd.read_csv(latest_sb)

    # Filter for main markets
    markets_df = df[df['market_key'].isin(['h2h', 'spreads', 'totals'])].copy()

    # Convert price (decimal odds) to implied probability
    markets_df['implied_prob'] = markets_df['price'].apply(decimal_to_probability)

    return markets_df


def calculate_betting_value(predictions, sportsbook):
    """
    Calculate betting value by comparing predictions vs market odds.

    Value = (Our probability * Decimal Odds) - 1
    Positive value means good bet.
    """
    value_bets = []

    for _, pred in predictions.iterrows():
        event_id = pred['event_id']
        home_team = pred['home_team']
        away_team = pred['away_team']
        pred_spread = pred['predicted_spread']
        pred_total = pred['predicted_total']

        # Filter sportsbook for this game
        game_odds = sportsbook[sportsbook['event_id'] == event_id]

        if len(game_odds) == 0:
            continue

        # Get average odds across bookmakers for each market
        h2h_odds = game_odds[game_odds['market_key'] == 'h2h'].groupby('outcome_name').agg({
            'price': 'mean',
            'implied_prob': 'mean'
        }).reset_index()

        totals_odds = game_odds[game_odds['market_key'] == 'totals'].groupby('outcome_name').agg({
            'price': 'mean',
            'implied_prob': 'mean'
        }).reset_index()

        # Calculate our win probabilities based on spread
        # Simple model: convert spread to win probability
        # Roughly: each point of spread = ~2.5% win probability difference
        spread_to_prob_factor = 0.025
        home_win_prob = 0.5 + (pred_spread * spread_to_prob_factor)
        away_win_prob = 1 - home_win_prob

        # H2H Value Bets
        home_h2h = h2h_odds[h2h_odds['outcome_name'] == home_team]
        away_h2h = h2h_odds[h2h_odds['outcome_name'] == away_team]

        if not home_h2h.empty:
            home_odds = home_h2h.iloc[0]['price']
            home_implied = home_h2h.iloc[0]['implied_prob']
            home_value = (home_win_prob * home_odds) - 1

            value_bets.append({
                'event_id': event_id,
                'game': f"{away_team} @ {home_team}",
                'market': 'Moneyline',
                'bet_on': home_team,
                'our_prob': home_win_prob,
                'market_implied_prob': home_implied,
                'decimal_odds': home_odds,
                'expected_value': home_value,
                'edge': home_win_prob - home_implied,
                'predicted_spread': pred_spread,
                'predicted_total': pred_total
            })

        if not away_h2h.empty:
            away_odds = away_h2h.iloc[0]['price']
            away_implied = away_h2h.iloc[0]['implied_prob']
            away_value = (away_win_prob * away_odds) - 1

            value_bets.append({
                'event_id': event_id,
                'game': f"{away_team} @ {home_team}",
                'market': 'Moneyline',
                'bet_on': away_team,
                'our_prob': away_win_prob,
                'market_implied_prob': away_implied,
                'decimal_odds': away_odds,
                'expected_value': away_value,
                'edge': away_win_prob - away_implied,
                'predicted_spread': pred_spread,
                'predicted_total': pred_total
            })

        # Totals Value
        # Our prediction vs market
        if not totals_odds.empty:
            # We need to get the line (total points)
            # For now, assume we compare our prediction to market perception
            over_odds = totals_odds[totals_odds['outcome_name'] == 'Over']
            under_odds = totals_odds[totals_odds['outcome_name'] == 'Under']

            if not over_odds.empty and not under_odds.empty:
                over_price = over_odds.iloc[0]['price']
                under_price = under_odds.iloc[0]['price']
                over_implied = over_odds.iloc[0]['implied_prob']
                under_implied = under_odds.iloc[0]['implied_prob']

                # Estimate market total from implied probabilities
                # If over/under are balanced, market total should be close to our prediction
                market_total = pred_total  # Simplified assumption

                # Calculate our probability of over/under
                # If we predict higher than market, we like over
                our_over_prob = 0.55 if pred_total > market_total else 0.45
                our_under_prob = 1 - our_over_prob

                over_value = (our_over_prob * over_price) - 1
                under_value = (our_under_prob * under_price) - 1

                value_bets.append({
                    'event_id': event_id,
                    'game': f"{away_team} @ {home_team}",
                    'market': 'Total',
                    'bet_on': f"Over {market_total}",
                    'our_prob': our_over_prob,
                    'market_implied_prob': over_implied,
                    'decimal_odds': over_price,
                    'expected_value': over_value,
                    'edge': our_over_prob - over_implied,
                    'predicted_spread': pred_spread,
                    'predicted_total': pred_total
                })

                value_bets.append({
                    'event_id': event_id,
                    'game': f"{away_team} @ {home_team}",
                    'market': 'Total',
                    'bet_on': f"Under {market_total}",
                    'our_prob': our_under_prob,
                    'market_implied_prob': under_implied,
                    'decimal_odds': under_price,
                    'expected_value': under_value,
                    'edge': our_under_prob - under_implied,
                    'predicted_spread': pred_spread,
                    'predicted_total': pred_total
                })

    return pd.DataFrame(value_bets)


def create_value_visualizations(value_df, output_dir):
    """Create visualizations for betting value analysis."""

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Colors
    GREEN = '#27ae60'
    RED = '#c0392b'
    YELLOW = '#f39c12'
    GRAY = '#7f8c8d'

    # =========================================================================
    # 1. BET RECOMMENDATIONS TABLE - The main actionable chart
    # =========================================================================
    
    # Sort by expected value and add recommendation
    df_sorted = value_df.copy()
    df_sorted['recommendation'] = df_sorted['expected_value'].apply(
        lambda x: '✅ APOSTAR' if x > 0.02 else ('⚠️ CONSIDERAR' if x > 0 else '❌ EVITAR')
    )
    df_sorted = df_sorted.sort_values('expected_value', ascending=False)
    
    # Create figure
    n_bets = len(df_sorted)
    fig_height = max(8, n_bets * 0.45 + 2)
    fig, ax = plt.subplots(figsize=(14, fig_height))
    ax.axis('off')
    
    # Title
    fig.suptitle('🎰 RECOMENDACIONES DE APUESTAS NBA', 
                fontsize=18, fontweight='bold', y=0.98)
    
    # Subtitle with date
    ax.text(0.5, 0.97, f'Análisis del {datetime.now().strftime("%d/%m/%Y %H:%M")}',
           transform=ax.transAxes, ha='center', fontsize=11, color=GRAY)
    
    # Table headers
    headers = ['APUESTA', 'MERCADO', 'PROB.\nNUESTRA', 'PROB.\nCASINO', 'MOMIO', 'EDGE', 'EV', 'RECOMENDACIÓN']
    col_widths = [0.22, 0.10, 0.09, 0.09, 0.08, 0.08, 0.08, 0.14]
    col_positions = [sum(col_widths[:i]) + 0.02 for i in range(len(col_widths))]
    
    # Draw header
    header_y = 0.92
    for i, (header, pos) in enumerate(zip(headers, col_positions)):
        ax.text(pos, header_y, header, transform=ax.transAxes,
               fontsize=10, fontweight='bold', va='center',
               bbox=dict(boxstyle='round,pad=0.3', facecolor='#2c3e50', edgecolor='none'),
               color='white')
    
    # Draw separator line
    ax.plot([0.02, 0.98], [0.90, 0.90], color='#2c3e50', linewidth=2, transform=ax.transAxes)
    
    # Draw rows
    row_height = 0.85 / max(n_bets, 1)
    
    for idx, (_, row) in enumerate(df_sorted.iterrows()):
        y_pos = 0.88 - (idx * row_height)
        
        # Row background color
        if row['expected_value'] > 0.02:
            bg_color = '#d5f5e3'  # Light green
        elif row['expected_value'] > 0:
            bg_color = '#fef9e7'  # Light yellow
        else:
            bg_color = '#fadbd8'  # Light red
        
        # Draw row background
        rect = plt.Rectangle((0.02, y_pos - row_height*0.4), 0.96, row_height*0.8,
                             transform=ax.transAxes, facecolor=bg_color, 
                             edgecolor='#bdc3c7', linewidth=0.5)
        ax.add_patch(rect)
        
        # Row data
        row_data = [
            f"{row['bet_on'][:25]}",
            row['market'],
            f"{row['our_prob']:.1%}",
            f"{row['market_implied_prob']:.1%}",
            f"{row['decimal_odds']:.2f}",
            f"{row['edge']:+.1%}",
            f"{row['expected_value']:+.3f}",
            row['recommendation']
        ]
        
        for col_idx, (data, pos) in enumerate(zip(row_data, col_positions)):
            # Special formatting for recommendation column
            if col_idx == 7:
                if '✅' in data:
                    color = GREEN
                    fontweight = 'bold'
                elif '⚠️' in data:
                    color = YELLOW
                    fontweight = 'bold'
                else:
                    color = RED
                    fontweight = 'normal'
            elif col_idx == 5:  # Edge column
                color = GREEN if row['edge'] > 0 else RED
                fontweight = 'bold'
            elif col_idx == 6:  # EV column
                color = GREEN if row['expected_value'] > 0 else RED
                fontweight = 'bold'
            else:
                color = '#2c3e50'
                fontweight = 'normal'
            
            ax.text(pos, y_pos, data, transform=ax.transAxes,
                   fontsize=9, va='center', color=color, fontweight=fontweight)
    
    # Legend at bottom
    legend_y = 0.88 - (n_bets * row_height) - 0.05
    ax.text(0.02, legend_y, 
           '📊 LEYENDA: Edge = Nuestra Prob - Prob Casino | EV = (Nuestra Prob × Momio) - 1 | EV > 0 = Apuesta con valor',
           transform=ax.transAxes, fontsize=9, color=GRAY, style='italic')
    
    plt.tight_layout()
    plt.savefig(output_dir / f'bet_recommendations_{timestamp}.png', dpi=300, bbox_inches='tight')
    print(f"Saved: bet_recommendations_{timestamp}.png")
    plt.close()

    # =========================================================================
    # 2. PROBABILITY HEATMAP - Keep the one you liked
    # =========================================================================

    # Probability Comparison Heatmap - Moneyline only
    moneyline_df = value_df[value_df['market'] == 'Moneyline'].copy()
    
    if len(moneyline_df) > 0:
        prob_comparison = moneyline_df.pivot_table(
            values=['our_prob', 'market_implied_prob'],
            index='bet_on',
            aggfunc='mean'
        )

        # Calculate edge for sorting
        prob_comparison['edge'] = prob_comparison['our_prob'] - prob_comparison['market_implied_prob']
        prob_comparison = prob_comparison.sort_values('edge', ascending=False)
        prob_comparison = prob_comparison.drop('edge', axis=1)
        
        n_teams = len(prob_comparison)
        fig_height = max(4, n_teams * 0.5)
        
        plt.figure(figsize=(8, fig_height))
        sns.heatmap(
            prob_comparison,
            annot=True,
            fmt='.2f',
            cmap='RdYlGn',
            center=0.5,
            vmin=0,
            vmax=1,
            cbar_kws={'label': 'Probabilidad'},
            annot_kws={'size': 10}
        )
        plt.xlabel('Tipo de Probabilidad', fontsize=11)
        plt.ylabel('Equipo', fontsize=11)
        plt.title('Moneyline: Nuestras Predicciones vs Odds del Casino\n(ordenado por edge)', fontsize=12)
        plt.tight_layout()
        plt.savefig(output_dir / f'probability_heatmap_{timestamp}.png', dpi=300, bbox_inches='tight')
        print(f"Saved: probability_heatmap_{timestamp}.png")
        plt.close()



def print_value_summary(value_df):
    """Print summary statistics of value bets."""
    print("\n" + "="*80)
    print("BETTING VALUE ANALYSIS SUMMARY")
    print("="*80)

    # Overall statistics
    print(f"\nTotal bets analyzed: {len(value_df)}")
    print(f"Positive EV bets: {len(value_df[value_df['expected_value'] > 0])}")
    print(f"Negative EV bets: {len(value_df[value_df['expected_value'] < 0])}")

    print(f"\nAverage EV: {value_df['expected_value'].mean():.4f}")
    print(f"Average Edge: {value_df['edge'].mean():.4f}")

    # By market
    print("\n" + "-"*80)
    print("BY MARKET TYPE:")
    print("-"*80)
    for market in value_df['market'].unique():
        market_df = value_df[value_df['market'] == market]
        pos_ev = len(market_df[market_df['expected_value'] > 0])
        print(f"\n{market}:")
        print(f"  Total bets: {len(market_df)}")
        print(f"  Positive EV: {pos_ev} ({pos_ev/len(market_df)*100:.1f}%)")
        print(f"  Avg EV: {market_df['expected_value'].mean():.4f}")
        print(f"  Avg Edge: {market_df['edge'].mean():.4f}")

    # Top value bets
    print("\n" + "-"*80)
    print("TOP 10 VALUE BETS:")
    print("-"*80)
    top_bets = value_df.nlargest(10, 'expected_value')[
        ['game', 'market', 'bet_on', 'expected_value', 'edge', 'decimal_odds']
    ]
    print(top_bets.to_string(index=False))

    # Worst bets (most negative EV)
    print("\n" + "-"*80)
    print("WORST 10 BETS (Avoid These):")
    print("-"*80)
    worst_bets = value_df.nsmallest(10, 'expected_value')[
        ['game', 'market', 'bet_on', 'expected_value', 'edge', 'decimal_odds']
    ]
    print(worst_bets.to_string(index=False))


def main():
    """Main execution function."""
    print("="*80)
    print("NBA BETTING VALUE ANALYSIS")
    print("="*80)

    # Paths
    backend_dir = Path(__file__).parent.parent
    odds_dir = backend_dir / 'odds'
    data_dir = backend_dir / 'daily' / 'data'
    graphics_dir = backend_dir / 'graphics'

    # Create graphics directory
    graphics_dir.mkdir(exist_ok=True)

    # Load data
    print("\n1. Loading predictions and sportsbook odds...")
    predictions = load_predictions(odds_dir)
    sportsbook = load_sportsbook_odds(data_dir)

    print(f"\nFound {len(predictions)} predicted games")
    print(f"Found {len(sportsbook)} sportsbook odds entries")

    # Calculate value
    print("\n2. Calculating betting value...")
    value_df = calculate_betting_value(predictions, sportsbook)

    if len(value_df) == 0:
        print("No value bets found!")
        return

    print(f"Analyzed {len(value_df)} potential bets")

    # Save value analysis to CSV
    output_csv = graphics_dir / f'value_analysis_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    value_df.to_csv(output_csv, index=False)
    print(f"\nSaved value analysis to: {output_csv}")

    # Print summary
    print_value_summary(value_df)

    # Create visualizations
    print("\n3. Creating visualizations...")
    create_value_visualizations(value_df, graphics_dir)

    print("\n" + "="*80)
    print("Analysis complete! Check backend/graphics/ for charts.")
    print("="*80)


if __name__ == '__main__':
    main()
