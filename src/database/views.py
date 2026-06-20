import os
import sys
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.database.models import engine as db_engine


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
        hs AS shots,
        hst AS shots_target,
        hc AS corners,
        hf AS fouls,
        hy + hr AS cards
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
        as_shots AS shots,
        ast AS shots_target,
        ac AS corners,
        af AS fouls,
        ay + ar AS cards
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


def create_materialized_views(engine: Engine):
    with engine.connect() as conn:
        conn.execute(text(_MV_TEAM_SEASON_STATS))
        conn.commit()


def refresh_views(db: Session):
    db.execute(text("REFRESH MATERIALIZED VIEW mv_team_season_stats"))
    db.commit()
    