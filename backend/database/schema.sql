-- 01_schema.sql
-- Creates the normalized schema for NBA game data

-- Teams table
CREATE TABLE teams (
    team_id BIGINT PRIMARY KEY,
    abbreviation VARCHAR(3) NOT NULL,
    team_name VARCHAR(50) NOT NULL,
    city VARCHAR(50) NOT NULL,
    conference VARCHAR(4),
    division VARCHAR(20)
);

-- Games table (one row per game)
CREATE TABLE games (
    game_id BIGINT PRIMARY KEY,
    game_date DATE NOT NULL,
    season INT NOT NULL,
    home_team_id BIGINT NOT NULL REFERENCES teams(team_id),
    away_team_id BIGINT NOT NULL REFERENCES teams(team_id),
    home_team_wins BOOLEAN NOT NULL,
    game_status VARCHAR(20) DEFAULT 'Final'
);

-- Game stats table (two rows per game - home and away)
CREATE TABLE game_stats (
    game_id BIGINT NOT NULL REFERENCES games(game_id),
    team_id BIGINT NOT NULL REFERENCES teams(team_id),
    is_home BOOLEAN NOT NULL,
    pts INT,
    fg_pct DECIMAL(5,3),
    ft_pct DECIMAL(5,3),
    fg3_pct DECIMAL(5,3),
    ast INT,
    reb INT,
    rest_days INT,
    PRIMARY KEY (game_id, team_id)
);

-- Team season stats table (aggregated stats by team and season)
CREATE TABLE team_season_stats (
    team_id BIGINT NOT NULL REFERENCES teams(team_id),
    season VARCHAR(10) NOT NULL,
    -- Basic stats
    gp INT,  -- Games Played
    w INT,   -- Wins
    l INT,   -- Losses
    w_pct DECIMAL(5,3),  -- Win Percentage
    min_avg DECIMAL(5,1),  -- Average minutes
    -- Offensive stats
    pts_avg DECIMAL(5,1),  -- Points per game
    fgm_avg DECIMAL(5,1),  -- Field goals made
    fga_avg DECIMAL(5,1),  -- Field goals attempted
    fg_pct DECIMAL(5,3),   -- Field goal percentage
    fg3m_avg DECIMAL(5,1), -- 3-pointers made
    fg3a_avg DECIMAL(5,1), -- 3-pointers attempted
    fg3_pct DECIMAL(5,3),  -- 3-point percentage
    ftm_avg DECIMAL(5,1),  -- Free throws made
    fta_avg DECIMAL(5,1),  -- Free throws attempted
    ft_pct DECIMAL(5,3),   -- Free throw percentage
    -- Rebounding stats
    oreb_avg DECIMAL(5,1), -- Offensive rebounds
    dreb_avg DECIMAL(5,1), -- Defensive rebounds
    reb_avg DECIMAL(5,1),  -- Total rebounds
    -- Other stats
    ast_avg DECIMAL(5,1),  -- Assists
    tov_avg DECIMAL(5,1),  -- Turnovers
    stl_avg DECIMAL(5,1),  -- Steals
    blk_avg DECIMAL(5,1),  -- Blocks
    blka_avg DECIMAL(5,1), -- Blocks against
    pf_avg DECIMAL(5,1),   -- Personal fouls
    pfd_avg DECIMAL(5,1),  -- Personal fouls drawn
    plus_minus DECIMAL(6,1), -- Plus/Minus
    -- Opponent stats
    opp_pts_avg DECIMAL(5,1),
    opp_fg_pct DECIMAL(5,3),
    opp_fg3_pct DECIMAL(5,3),
    opp_ft_pct DECIMAL(5,3),
    opp_reb_avg DECIMAL(5,1),
    opp_ast_avg DECIMAL(5,1),
    opp_tov_avg DECIMAL(5,1),
    -- Rest day stats (0 days rest)
    rest_0_gp INT,
    rest_0_w INT,
    rest_0_l INT,
    rest_0_w_pct DECIMAL(5,3),
    rest_0_pts DECIMAL(5,1),
    rest_0_plus_minus DECIMAL(6,1),
    -- Rest day stats (1 day rest)
    rest_1_gp INT,
    rest_1_w INT,
    rest_1_l INT,
    rest_1_w_pct DECIMAL(5,3),
    rest_1_pts DECIMAL(5,1),
    rest_1_plus_minus DECIMAL(6,1),
    -- Rest day stats (2 days rest)
    rest_2_gp INT,
    rest_2_w INT,
    rest_2_l INT,
    rest_2_w_pct DECIMAL(5,3),
    rest_2_pts DECIMAL(5,1),
    rest_2_plus_minus DECIMAL(6,1),
    -- Rest day stats (3 days rest)
    rest_3_gp INT,
    rest_3_w INT,
    rest_3_l INT,
    rest_3_w_pct DECIMAL(5,3),
    rest_3_pts DECIMAL(5,1),
    rest_3_plus_minus DECIMAL(6,1),
    -- Rest day stats (4+ days rest)
    rest_4plus_gp INT,
    rest_4plus_w INT,
    rest_4plus_l INT,
    rest_4plus_w_pct DECIMAL(5,3),
    rest_4plus_pts DECIMAL(5,1),
    rest_4plus_plus_minus DECIMAL(6,1),
    PRIMARY KEY (team_id, season)
);

-- Indexes for common queries
CREATE INDEX idx_games_date ON games(game_date);
CREATE INDEX idx_games_season ON games(season);
CREATE INDEX idx_games_home_team ON games(home_team_id);
CREATE INDEX idx_games_away_team ON games(away_team_id);
CREATE INDEX idx_game_stats_team ON game_stats(team_id);
CREATE INDEX idx_team_season_stats_season ON team_season_stats(season);
CREATE INDEX idx_team_season_stats_team ON team_season_stats(team_id);

-- Insert NBA teams (IDs match NBA API)
INSERT INTO teams (team_id, abbreviation, team_name, city, conference, division) VALUES
(1610612737, 'ATL', 'Hawks', 'Atlanta', 'East', 'Southeast'),
(1610612738, 'BOS', 'Celtics', 'Boston', 'East', 'Atlantic'),
(1610612739, 'CLE', 'Cavaliers', 'Cleveland', 'East', 'Central'),
(1610612740, 'NOP', 'Pelicans', 'New Orleans', 'West', 'Southwest'),
(1610612741, 'CHI', 'Bulls', 'Chicago', 'East', 'Central'),
(1610612742, 'DAL', 'Mavericks', 'Dallas', 'West', 'Southwest'),
(1610612743, 'DEN', 'Nuggets', 'Denver', 'West', 'Northwest'),
(1610612744, 'GSW', 'Warriors', 'Golden State', 'West', 'Pacific'),
(1610612745, 'HOU', 'Rockets', 'Houston', 'West', 'Southwest'),
(1610612746, 'LAC', 'Clippers', 'Los Angeles', 'West', 'Pacific'),
(1610612747, 'LAL', 'Lakers', 'Los Angeles', 'West', 'Pacific'),
(1610612748, 'MIA', 'Heat', 'Miami', 'East', 'Southeast'),
(1610612749, 'MIL', 'Bucks', 'Milwaukee', 'East', 'Central'),
(1610612750, 'MIN', 'Timberwolves', 'Minnesota', 'West', 'Northwest'),
(1610612751, 'BKN', 'Nets', 'Brooklyn', 'East', 'Atlantic'),
(1610612752, 'NYK', 'Knicks', 'New York', 'East', 'Atlantic'),
(1610612753, 'ORL', 'Magic', 'Orlando', 'East', 'Southeast'),
(1610612754, 'IND', 'Pacers', 'Indiana', 'East', 'Central'),
(1610612755, 'PHI', '76ers', 'Philadelphia', 'East', 'Atlantic'),
(1610612756, 'PHX', 'Suns', 'Phoenix', 'West', 'Pacific'),
(1610612757, 'POR', 'Trail Blazers', 'Portland', 'West', 'Northwest'),
(1610612758, 'SAC', 'Kings', 'Sacramento', 'West', 'Pacific'),
(1610612759, 'SAS', 'Spurs', 'San Antonio', 'West', 'Southwest'),
(1610612760, 'OKC', 'Thunder', 'Oklahoma City', 'West', 'Northwest'),
(1610612761, 'TOR', 'Raptors', 'Toronto', 'East', 'Atlantic'),
(1610612762, 'UTA', 'Jazz', 'Utah', 'West', 'Northwest'),
(1610612763, 'MEM', 'Grizzlies', 'Memphis', 'West', 'Southwest'),
(1610612764, 'WAS', 'Wizards', 'Washington', 'East', 'Southeast'),
(1610612765, 'DET', 'Pistons', 'Detroit', 'East', 'Central'),
(1610612766, 'CHA', 'Hornets', 'Charlotte', 'East', 'Southeast');
