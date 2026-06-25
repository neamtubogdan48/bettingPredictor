from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session


# This materialized view aggregates team statistics for each season and division, 
# including overall, home, and away performance metrics. 
# It calculates total matches played, goals scored and conceded, points, wins, draws, losses, 
# and average statistics for home and away games. The view also ranks teams based on their performance 
# in each season and division.
_MV_TEAM_SEASON_STATS = """
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_team_season_stats AS
WITH base AS (
    SELECT
        home_team AS team,
        'Home' AS venue,
        div,
        season,
        fthg AS goals_scored,
        ftag AS goals_conceded,
        CASE WHEN ftr = 'H' THEN 3 WHEN ftr = 'D' THEN 1 ELSE 0 END AS points,
        home_shots AS shots,
        hst AS shots_target,
        hc AS corners,
        hf AS fouls,
         hy + hr * 2 AS cards
    FROM matches
    WHERE fthg IS NOT NULL

    UNION ALL

    SELECT
        away_team AS team,
        'Away' AS venue,
        div,
        season,
        ftag AS goals_scored,
        fthg AS goals_conceded,
        CASE WHEN ftr = 'A' THEN 3 WHEN ftr = 'D' THEN 1 ELSE 0 END AS points,
         away_shots AS shots,
        ast AS shots_target,
        ac AS corners,
        af AS fouls,
         ay + ar * 2 AS cards
    FROM matches
    WHERE ftag IS NOT NULL
),
aggregated AS (
    SELECT
        team,
        season,
        div,
        COUNT(*) AS matches_played,
        SUM(goals_scored) AS goals_scored,
        SUM(goals_conceded) AS goals_conceded,
        SUM(points) AS points,
        SUM(CASE WHEN points = 3 THEN 1 ELSE 0 END) AS wins,
        SUM(CASE WHEN points = 1 THEN 1 ELSE 0 END) AS draws,
        SUM(CASE WHEN points = 0 THEN 1 ELSE 0 END) AS losses,

        SUM(CASE WHEN venue = 'Home' THEN 1 ELSE 0 END) AS home_matches_played,
        SUM(CASE WHEN venue = 'Home' THEN goals_scored ELSE 0 END) AS home_goals_scored,
        SUM(CASE WHEN venue = 'Home' THEN goals_conceded ELSE 0 END) AS home_goals_conceded,
        SUM(CASE WHEN venue = 'Home' THEN points ELSE 0 END) AS home_points,

        SUM(CASE WHEN venue = 'Away' THEN 1 ELSE 0 END) AS away_matches_played,
        SUM(CASE WHEN venue = 'Away' THEN goals_scored ELSE 0 END) AS away_goals_scored,
        SUM(CASE WHEN venue = 'Away' THEN goals_conceded ELSE 0 END) AS away_goals_conceded,
        SUM(CASE WHEN venue = 'Away' THEN points ELSE 0 END) AS away_points,

        AVG(CASE WHEN venue = 'Home' THEN goals_scored ELSE NULL END) AS avg_home_goals_scored,
        AVG(CASE WHEN venue = 'Home' THEN goals_conceded ELSE NULL END) AS avg_home_goals_conceded,
        AVG(CASE WHEN venue = 'Home' THEN shots ELSE NULL END) AS avg_home_shots,
        AVG(CASE WHEN venue = 'Home' THEN shots_target ELSE NULL END) AS avg_home_shots_target,
        AVG(CASE WHEN venue = 'Home' THEN corners ELSE NULL END) AS avg_home_corners,
        AVG(CASE WHEN venue = 'Home' THEN fouls ELSE NULL END) AS avg_home_fouls,
        AVG(CASE WHEN venue = 'Home' THEN cards ELSE NULL END) AS avg_home_cards,

        AVG(CASE WHEN venue = 'Away' THEN goals_scored ELSE NULL END) AS avg_away_goals_scored,
        AVG(CASE WHEN venue = 'Away' THEN goals_conceded ELSE NULL END) AS avg_away_goals_conceded,
        AVG(CASE WHEN venue = 'Away' THEN shots ELSE NULL END) AS avg_away_shots,
        AVG(CASE WHEN venue = 'Away' THEN shots_target ELSE NULL END) AS avg_away_shots_target,
        AVG(CASE WHEN venue = 'Away' THEN corners ELSE NULL END) AS avg_away_corners,
        AVG(CASE WHEN venue = 'Away' THEN fouls ELSE NULL END) AS avg_away_fouls,
        AVG(CASE WHEN venue = 'Away' THEN cards ELSE NULL END) AS avg_away_cards
    FROM base
    GROUP BY team, season, div
)
SELECT
    RANK() OVER (PARTITION BY season, div ORDER BY points DESC, (goals_scored - goals_conceded) DESC) AS overall_position,
    team,
    matches_played,
    goals_scored,
    goals_conceded,
    points,
    wins,
    draws,
    losses,

    RANK() OVER (PARTITION BY season, div ORDER BY home_points DESC, (home_goals_scored - home_goals_conceded) DESC) AS home_position,
    home_matches_played,
    home_goals_scored,
    home_goals_conceded,
    home_points,

    RANK() OVER (PARTITION BY season, div ORDER BY away_points DESC, (away_goals_scored - away_goals_conceded) DESC) AS away_position,
    away_matches_played,
    away_goals_scored,
    away_goals_conceded,
    away_points,

    avg_home_goals_scored,
    avg_home_goals_conceded,
    avg_home_shots,
    avg_home_shots_target,
    avg_home_corners,
    avg_home_fouls,
    avg_home_cards,

    avg_away_goals_scored,
    avg_away_goals_conceded,
    avg_away_shots,
    avg_away_shots_target,
    avg_away_corners,
    avg_away_fouls,
    avg_away_cards,

    season,
    div
FROM aggregated
"""


# Create the materialized view and its indexes
def create_materialized_views(engine: Engine):
    with engine.connect() as conn:
        conn.execute(text(_MV_TEAM_SEASON_STATS))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_mv_team_season_div ON mv_team_season_stats (season, div)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_mv_team_season_div_team ON mv_team_season_stats (season, div, team)"))
        conn.commit()


# Update the materialized view with the latest data
def refresh_views(db: Session):
    db.execute(text("REFRESH MATERIALIZED VIEW mv_team_season_stats"))
    db.commit()
    