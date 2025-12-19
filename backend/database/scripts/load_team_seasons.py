#!/usr/bin/env python3
"""
Load team season statistics from all_seasons.csv into the database.
"""

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
import os
import sys

# Add parent directory to path to import from load_data
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Database connection (will be imported from load_data or set via env)
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': os.getenv('DB_PORT', '5433'),
    'database': os.getenv('DB_NAME', 'sports_odds'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'Messi101010!!!')
}

def load_csv(filepath):
    """Load and prepare the CSV data."""
    print(f"Loading CSV from {filepath}...")
    df = pd.read_csv(filepath)
    print(f"Loaded {len(df)} team-season records")
    return df

def transform_team_seasons(df):
    """Transform the dataframe to match database schema."""
    print("Transforming data...")

    # Create a copy and rename columns to match database
    transformed = df.copy()

    # Column mapping from CSV to database
    column_mapping = {
        'TEAM_ID': 'team_id',
        'SEASON': 'season',
        'GP': 'gp',
        'W': 'w',
        'L': 'l',
        'W_PCT': 'w_pct',
        'MIN': 'min_avg',
        'PTS': 'pts_avg',
        'FGM': 'fgm_avg',
        'FGA': 'fga_avg',
        'FG_PCT': 'fg_pct',
        'FG3M': 'fg3m_avg',
        'FG3A': 'fg3a_avg',
        'FG3_PCT': 'fg3_pct',
        'FTM': 'ftm_avg',
        'FTA': 'fta_avg',
        'FT_PCT': 'ft_pct',
        'OREB': 'oreb_avg',
        'DREB': 'dreb_avg',
        'REB': 'reb_avg',
        'AST': 'ast_avg',
        'TOV': 'tov_avg',
        'STL': 'stl_avg',
        'BLK': 'blk_avg',
        'BLKA': 'blka_avg',
        'PF': 'pf_avg',
        'PFD': 'pfd_avg',
        'PLUS_MINUS': 'plus_minus',
        'OPP_PTS': 'opp_pts_avg',
        'OPP_FG_PCT': 'opp_fg_pct',
        'OPP_FG3_PCT': 'opp_fg3_pct',
        'OPP_FT_PCT': 'opp_ft_pct',
        'OPP_REB': 'opp_reb_avg',
        'OPP_AST': 'opp_ast_avg',
        'OPP_TOV': 'opp_tov_avg',
        'REST_0_GP': 'rest_0_gp',
        'REST_0_W': 'rest_0_w',
        'REST_0_L': 'rest_0_l',
        'REST_0_W_PCT': 'rest_0_w_pct',
        'REST_0_PTS': 'rest_0_pts',
        'REST_0_PLUS_MINUS': 'rest_0_plus_minus',
        'REST_1_GP': 'rest_1_gp',
        'REST_1_W': 'rest_1_w',
        'REST_1_L': 'rest_1_l',
        'REST_1_W_PCT': 'rest_1_w_pct',
        'REST_1_PTS': 'rest_1_pts',
        'REST_1_PLUS_MINUS': 'rest_1_plus_minus',
        'REST_2_GP': 'rest_2_gp',
        'REST_2_W': 'rest_2_w',
        'REST_2_L': 'rest_2_l',
        'REST_2_W_PCT': 'rest_2_w_pct',
        'REST_2_PTS': 'rest_2_pts',
        'REST_2_PLUS_MINUS': 'rest_2_plus_minus',
        'REST_3_GP': 'rest_3_gp',
        'REST_3_W': 'rest_3_w',
        'REST_3_L': 'rest_3_l',
        'REST_3_W_PCT': 'rest_3_w_pct',
        'REST_3_PTS': 'rest_3_pts',
        'REST_3_PLUS_MINUS': 'rest_3_plus_minus',
        'REST_4plus_GP': 'rest_4plus_gp',
        'REST_4plus_W': 'rest_4plus_w',
        'REST_4plus_L': 'rest_4plus_l',
        'REST_4plus_W_PCT': 'rest_4plus_w_pct',
        'REST_4plus_PTS': 'rest_4plus_pts',
        'REST_4plus_PLUS_MINUS': 'rest_4plus_plus_minus',
    }

    # Select and rename only the columns we need
    # Check which columns actually exist in the dataframe
    columns_to_keep = [col for col in column_mapping.keys() if col in transformed.columns]
    missing_columns = [col for col in column_mapping.keys() if col not in transformed.columns]
    
    if missing_columns:
        print(f"⚠️  Warning: Missing columns in CSV: {missing_columns}")
        print(f"   Available columns: {list(transformed.columns)[:10]}...")
    
    if not columns_to_keep:
        raise ValueError("No matching columns found between CSV and database schema!")
    
    transformed = transformed[columns_to_keep].copy()
    transformed.columns = [column_mapping[col] for col in columns_to_keep]

    print(f"✓ Transformed {len(transformed)} records with {len(columns_to_keep)} columns")
    return transformed

def insert_team_seasons(conn, df):
    """Insert team season stats into database."""
    cursor = conn.cursor()

    # Handle NaN values
    def safe_value(val):
        if pd.isna(val):
            return None
        return val

    # Prepare data as list of tuples
    data = []
    errors = []
    for idx, row in df.iterrows():
        try:
            data.append(tuple(safe_value(row[col]) for col in row.index))
        except Exception as e:
            errors.append((idx, str(e)))
            if len(errors) <= 5:  # Only show first 5 errors
                print(f"  ⚠️  Error processing row {idx}: {e}")
    
    if errors:
        print(f"  ⚠️  Total errors: {len(errors)} rows failed to process")
    
    if not data:
        raise ValueError("No valid data to insert! All rows failed processing.")

    # Create column list for query
    columns = ', '.join(df.columns)

    query = f"""
        INSERT INTO team_season_stats ({columns})
        VALUES %s
        ON CONFLICT (team_id, season) DO UPDATE SET
            gp = EXCLUDED.gp,
            w = EXCLUDED.w,
            l = EXCLUDED.l,
            w_pct = EXCLUDED.w_pct,
            min_avg = EXCLUDED.min_avg,
            pts_avg = EXCLUDED.pts_avg,
            fgm_avg = EXCLUDED.fgm_avg,
            fga_avg = EXCLUDED.fga_avg,
            fg_pct = EXCLUDED.fg_pct,
            fg3m_avg = EXCLUDED.fg3m_avg,
            fg3a_avg = EXCLUDED.fg3a_avg,
            fg3_pct = EXCLUDED.fg3_pct,
            ftm_avg = EXCLUDED.ftm_avg,
            fta_avg = EXCLUDED.fta_avg,
            ft_pct = EXCLUDED.ft_pct,
            oreb_avg = EXCLUDED.oreb_avg,
            dreb_avg = EXCLUDED.dreb_avg,
            reb_avg = EXCLUDED.reb_avg,
            ast_avg = EXCLUDED.ast_avg,
            tov_avg = EXCLUDED.tov_avg,
            stl_avg = EXCLUDED.stl_avg,
            blk_avg = EXCLUDED.blk_avg,
            blka_avg = EXCLUDED.blka_avg,
            pf_avg = EXCLUDED.pf_avg,
            pfd_avg = EXCLUDED.pfd_avg,
            plus_minus = EXCLUDED.plus_minus,
            opp_pts_avg = EXCLUDED.opp_pts_avg,
            opp_fg_pct = EXCLUDED.opp_fg_pct,
            opp_fg3_pct = EXCLUDED.opp_fg3_pct,
            opp_ft_pct = EXCLUDED.opp_ft_pct,
            opp_reb_avg = EXCLUDED.opp_reb_avg,
            opp_ast_avg = EXCLUDED.opp_ast_avg,
            opp_tov_avg = EXCLUDED.opp_tov_avg,
            rest_0_gp = EXCLUDED.rest_0_gp,
            rest_0_w = EXCLUDED.rest_0_w,
            rest_0_l = EXCLUDED.rest_0_l,
            rest_0_w_pct = EXCLUDED.rest_0_w_pct,
            rest_0_pts = EXCLUDED.rest_0_pts,
            rest_0_plus_minus = EXCLUDED.rest_0_plus_minus,
            rest_1_gp = EXCLUDED.rest_1_gp,
            rest_1_w = EXCLUDED.rest_1_w,
            rest_1_l = EXCLUDED.rest_1_l,
            rest_1_w_pct = EXCLUDED.rest_1_w_pct,
            rest_1_pts = EXCLUDED.rest_1_pts,
            rest_1_plus_minus = EXCLUDED.rest_1_plus_minus,
            rest_2_gp = EXCLUDED.rest_2_gp,
            rest_2_w = EXCLUDED.rest_2_w,
            rest_2_l = EXCLUDED.rest_2_l,
            rest_2_w_pct = EXCLUDED.rest_2_w_pct,
            rest_2_pts = EXCLUDED.rest_2_pts,
            rest_2_plus_minus = EXCLUDED.rest_2_plus_minus,
            rest_3_gp = EXCLUDED.rest_3_gp,
            rest_3_w = EXCLUDED.rest_3_w,
            rest_3_l = EXCLUDED.rest_3_l,
            rest_3_w_pct = EXCLUDED.rest_3_w_pct,
            rest_3_pts = EXCLUDED.rest_3_pts,
            rest_3_plus_minus = EXCLUDED.rest_3_plus_minus,
            rest_4plus_gp = EXCLUDED.rest_4plus_gp,
            rest_4plus_w = EXCLUDED.rest_4plus_w,
            rest_4plus_l = EXCLUDED.rest_4plus_l,
            rest_4plus_w_pct = EXCLUDED.rest_4plus_w_pct,
            rest_4plus_pts = EXCLUDED.rest_4plus_pts,
            rest_4plus_plus_minus = EXCLUDED.rest_4plus_plus_minus
    """

    try:
        execute_values(cursor, query, data, page_size=100)
        rows_affected = cursor.rowcount
        conn.commit()
        
        # Verify insertion
        cursor.execute("SELECT COUNT(*) FROM team_season_stats")
        count_after = cursor.fetchone()[0]
        print(f"✓ Inserted/Updated {rows_affected} team season records")
        print(f"  Total records in table now: {count_after}")
        
        if rows_affected == 0 and len(data) > 0:
            print("⚠️  Warning: No rows were inserted/updated despite having data!")
            print("  This might indicate a conflict with existing data or a constraint issue.")
    except Exception as e:
        conn.rollback()
        print(f"✗ Error inserting data: {e}")
        print(f"  Error type: {type(e).__name__}")
        print(f"  Number of rows attempted: {len(data)}")
        # Print more details for debugging
        import traceback
        traceback.print_exc()
        raise
    finally:
        cursor.close()

def main():
    # Path to CSV
    csv_path = os.getenv('ALL_SEASONS_CSV_PATH', '../data/all_seasons.csv')
    if not os.path.exists(csv_path):
        csv_path = './data/all_seasons.csv'
    if not os.path.exists(csv_path):
        csv_path = '../../data/all_seasons.csv'
    if not os.path.exists(csv_path):
        csv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'all_seasons.csv')
    
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Could not find all_seasons.csv. Tried: {csv_path}")

    print(f"Using CSV: {csv_path}")
    
    # Load and transform
    df = load_csv(csv_path)
    print(f"CSV has {len(df)} rows and {len(df.columns)} columns")
    print(f"Sample columns: {list(df.columns[:5])}...")
    
    transformed_df = transform_team_seasons(df)
    print(f"Transformed dataframe has {len(transformed_df)} rows and {len(transformed_df.columns)} columns")

    # Connect and insert
    print(f"\nConnecting to database at {DB_CONFIG['host']}:{DB_CONFIG['port']}...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print("✓ Database connection successful")
    except Exception as e:
        print(f"✗ Failed to connect to database: {e}")
        print(f"  Config: host={DB_CONFIG['host']}, port={DB_CONFIG['port']}, db={DB_CONFIG['database']}, user={DB_CONFIG['user']}")
        raise

    try:
        # Check team_ids exist before inserting
        print("\nVerifying team_ids exist in database...")
        cursor = conn.cursor()
        cursor.execute("SELECT team_id FROM teams")
        existing_team_ids = {row[0] for row in cursor.fetchall()}
        print(f"  Found {len(existing_team_ids)} teams in database")
        
        # Check if all team_ids in CSV exist
        csv_team_ids = set(transformed_df['team_id'].unique())
        missing_team_ids = csv_team_ids - existing_team_ids
        if missing_team_ids:
            print(f"  ⚠️  Warning: {len(missing_team_ids)} team_ids in CSV don't exist in database:")
            print(f"     {sorted(list(missing_team_ids))[:10]}...")
            # Filter out missing team_ids
            transformed_df = transformed_df[transformed_df['team_id'].isin(existing_team_ids)]
            print(f"  Filtered to {len(transformed_df)} rows with valid team_ids")
        else:
            print(f"  ✓ All {len(csv_team_ids)} team_ids exist in database")
        cursor.close()
        
        if len(transformed_df) == 0:
            raise ValueError("No valid rows to insert after filtering!")
        
        print("\nInserting team season stats...")
        insert_team_seasons(conn, transformed_df)

        print("\nDone! Verifying counts...")
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM team_season_stats")
        count = cursor.fetchone()[0]
        print(f"  Team season stats: {count}")
        if count == 0:
            print("  ⚠️  WARNING: Table is still empty after insertion!")
        cursor.execute("SELECT COUNT(DISTINCT season) FROM team_season_stats")
        print(f"  Unique seasons: {cursor.fetchone()[0]}")
        cursor.execute("SELECT COUNT(DISTINCT team_id) FROM team_season_stats")
        print(f"  Unique teams: {cursor.fetchone()[0]}")
        cursor.close()

    finally:
        conn.close()

if __name__ == '__main__':
    main()
