from datetime import date
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
from src.database.models import Match, Fixture, Prediction
from src.api.api_utils import _match_to_dict, calculate_rolling_avg, _row_to_dict


# Class to represent a row from the database as an object 
class _Row:
    __slots__ = ("__dict__",)
    def __init__(self, mapping: dict):
        self.__dict__.update(mapping)


# SQL query to fetch recent matches for both home and away teams, including location-specific context
_BATCH_MATCH_SQL = text("""
    (SELECT *, 'home_overall' AS _tag FROM matches
     WHERE home_team = :home ORDER BY date DESC LIMIT 10)
    UNION ALL
    (SELECT *, 'home_overall' AS _tag FROM matches
     WHERE away_team = :home ORDER BY date DESC LIMIT 10)
    UNION ALL
    (SELECT *, 'away_overall' AS _tag FROM matches
     WHERE home_team = :away ORDER BY date DESC LIMIT 10)
    UNION ALL
    (SELECT *, 'away_overall' AS _tag FROM matches
     WHERE away_team = :away ORDER BY date DESC LIMIT 10)
    UNION ALL
    (SELECT *, 'home_context' AS _tag FROM matches
     WHERE home_team = :home ORDER BY date DESC LIMIT 10)
    UNION ALL
    (SELECT *, 'away_context' AS _tag FROM matches
     WHERE away_team = :away ORDER BY date DESC LIMIT 10)
""")


# Fetches recent matches for both home and away teams and organizes them into a structured dictionary
def _fetch_team_matches_batched(db: Session, home_team: str, away_team: str):
    result = db.execute(_BATCH_MATCH_SQL, {"home": home_team, "away": away_team})
    columns = list(result.keys())
    rows = result.fetchall()

    tagged: dict[str, list[dict]] = {
        "home_overall": [], "away_overall": [],
        "home_context": [], "away_context": [],
    }
    for row in rows:
        d = dict(zip(columns, row))
        tag = d.pop("_tag")
        tagged[tag].append(d)

    return {
        "recent_home": [_Row(d) for d in tagged["home_overall"]],
        "recent_away": [_Row(d) for d in tagged["away_overall"]],
        "home_context": [_Row(d) for d in tagged["home_context"]],
        "away_context": [_Row(d) for d in tagged["away_context"]],
    }


# SQL query to fetch head-to-head matches between two teams, ordered by date
_H2H_SQL = text("""
    (SELECT * FROM matches
     WHERE home_team = :home AND away_team = :away ORDER BY date DESC)
    UNION ALL
    (SELECT * FROM matches
     WHERE home_team = :away AND away_team = :home ORDER BY date DESC)
    ORDER BY date DESC
""")


# Fetches head-to-head matches between two teams and returns them as a list of _Row objects
def _fetch_h2h_matches(db: Session, home_team: str, away_team: str):
    result = db.execute(_H2H_SQL, {"home": home_team, "away": away_team})
    columns = list(result.keys())
    rows = result.fetchall()
    return [_Row(dict(zip(columns, row))) for row in rows]


# Determines the recent form of a team based on their last matches, returning a list of results (W, D, L)
def determine_form(matches, team_name, limit=5):
    form = []
    for m in matches[:limit]:
        if m.ftr == "D":
            form.append("D")
        elif (m.home_team == team_name and m.ftr == "H") or (m.away_team == team_name and m.ftr == "A"):
            form.append("W")
        else:
            form.append("L")
    return form


# Calculates head-to-head statistics between two teams based on their past matches
def calculate_h2h_stats(h2h_list, home_team, away_team):
    home_wins = 0
    away_wins = 0
    draws = 0
    for m in h2h_list:
        if m.ftr == "D":
            draws += 1
        elif m.home_team == home_team and m.ftr == "H":
            home_wins += 1
        elif m.away_team == home_team and m.ftr == "A":
            home_wins += 1
        elif m.home_team == away_team and m.ftr == "H":
            away_wins += 1
        elif m.away_team == away_team and m.ftr == "A":
            away_wins += 1
    return {
        "total": len(h2h_list),
        "home_wins": home_wins,
        "away_wins": away_wins,
        "draws": draws,
    }


# Retrieves match analysis data for a specific fixture
def get_match_analysis_data(fixture_id: int, db: Session) -> dict:
    # Fetch the fixture and its associated prediction from the database
    row = (
        db.query(Fixture, Prediction)
        .outerjoin(Prediction, Prediction.fixture_id == Fixture.id)
        .filter(Fixture.id == fixture_id)
        .first()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Fixture not found")

    fixture, prediction = row

    payload_value = prediction.payload if prediction is not None else None

    # Construct the match information dictionary
    match_info = {
        "date": str(fixture.date) if fixture.date else None,
        "time": str(fixture.time) if fixture.time else None,
        "home_team": fixture.home_team,
        "away_team": fixture.away_team,
        "div": fixture.div,
        "season": fixture.season,
        "avgh": fixture.avgh,
        "avgd": fixture.avgd,
        "avga": fixture.avga,
        "payload": payload_value,
    }

    home_team = fixture.home_team
    away_team = fixture.away_team
    season = fixture.season
    div = fixture.div

    # Define the columns to be retrieved from the database for team season statistics
    mv_columns = [
        "overall_position", "team", "matches_played", "goals_scored",
        "goals_conceded", "points",
        "wins", "draws", "losses",
        "home_position", "home_matches_played", "home_goals_scored",
        "home_goals_conceded", "home_points",
        "away_position", "away_matches_played", "away_goals_scored",
        "away_goals_conceded", "away_points",
        "avg_home_goals_scored", "avg_home_goals_conceded",
        "avg_home_shots", "avg_home_shots_target",
        "avg_home_corners", "avg_home_fouls", "avg_home_cards",
        "avg_away_goals_scored", "avg_away_goals_conceded",
        "avg_away_shots", "avg_away_shots_target",
        "avg_away_corners", "avg_away_fouls", "avg_away_cards",
        "season", "div",
    ]

    # Fetch team season statistics from the database
    try:
        mv_rows = db.execute(
            text("SELECT * FROM mv_team_season_stats WHERE season = :season AND div = :div"),
            {"season": season, "div": div},
        ).fetchall()
    except Exception:
        raise HTTPException(status_code=500, detail="Standings data unavailable")

    mv_data = [_row_to_dict(r, mv_columns) for r in mv_rows]
    
    # Sort the standings data into overall, home, and away tables based on positions
    overall_table = sorted(
        [r for r in mv_data if r["overall_position"] is not None],
        key=lambda r: r["overall_position"],
    )
    home_table = sorted(
        [r for r in mv_data if r["home_position"] is not None],
        key=lambda r: r["home_position"],
    )
    away_table = sorted(
        [r for r in mv_data if r["away_position"] is not None],
        key=lambda r: r["away_position"],
    )

    home_stats = next(
        (r for r in mv_data if r["team"] == home_team),
        None,
    )
    away_stats = next(
        (r for r in mv_data if r["team"] == away_team),
        None,
    )

    # Construct averages for home and away teams based on their statistics
    averages = {}
    if home_stats:
        averages["home"] = {
            "team": home_team,
            "avg_goals_scored": home_stats.get("avg_home_goals_scored"),
            "avg_goals_conceded": home_stats.get("avg_home_goals_conceded"),
            "avg_shots": home_stats.get("avg_home_shots"),
            "avg_shots_target": home_stats.get("avg_home_shots_target"),
            "avg_corners": home_stats.get("avg_home_corners"),
            "avg_fouls": home_stats.get("avg_home_fouls"),
            "avg_cards": home_stats.get("avg_home_cards"),
        }
    if away_stats:
        averages["away"] = {
            "team": away_team,
            "avg_goals_scored": away_stats.get("avg_away_goals_scored"),
            "avg_goals_conceded": away_stats.get("avg_away_goals_conceded"),
            "avg_shots": away_stats.get("avg_away_shots"),
            "avg_shots_target": away_stats.get("avg_away_shots_target"),
            "avg_corners": away_stats.get("avg_away_corners"),
            "avg_fouls": away_stats.get("avg_away_fouls"),
            "avg_cards": away_stats.get("avg_away_cards"),
        }

    # Fetch recent matches for both teams and their head-to-head matches
    batched = _fetch_team_matches_batched(db, home_team, away_team)
    
    # Sort the recent matches by date in descending order and limit to the last 10 matches
    recent_home_matches = sorted(batched["recent_home"], key=lambda x: x.date, reverse=True)[:10]
    recent_away_matches = sorted(batched["recent_away"], key=lambda x: x.date, reverse=True)[:10]
    
    home_context_matches = batched["home_context"]
    away_context_matches = batched["away_context"]

    h2h_matches = _fetch_h2h_matches(db, home_team, away_team)
    
    # Calculate dynamic averages based on the last 5 matches for both teams
    dynamic_averages = {
        "home_team_last_5_overall": calculate_rolling_avg(
            recent_home_matches, home_team, limit=5
        ),
        "away_team_last_5_overall": calculate_rolling_avg(
            recent_away_matches, away_team, limit=5
        ),
        "home_team_last_5_home": calculate_rolling_avg(
            home_context_matches, home_team, limit=5
        ),
        "away_team_last_5_away": calculate_rolling_avg(
            away_context_matches, away_team, limit=5
        ),
    }

    # Check if the fixture date is in the past and fetch actual match statistics if available
    actual_stats = None
    if fixture.date and fixture.date <= date.today():
        actual_stats_match = (
            db.query(Match)
            .filter(
                Match.home_team == home_team,
                Match.away_team == away_team,
                Match.date == fixture.date,
            )
            .first()
        )
        if actual_stats_match:
            actual_stats = _match_to_dict(actual_stats_match)

    # Determine the recent form of both teams based on their last matches
    form = {
        "home_team": determine_form(recent_home_matches, home_team),
        "away_team": determine_form(recent_away_matches, away_team),
    }

    # Calculate head-to-head statistics between the two teams
    h2h_stats = calculate_h2h_stats(h2h_matches, home_team, away_team)

    # Construct a detailed list of the last matches between the two teams 
    h2h_last_matches = {
        "home_team_detailed": [
            {
                "data": str(m.date),
                "home_team": m.home_team,
                "away_team": m.away_team,
                "home_goals": m.fthg,
                "away_goals": m.ftag,
                "final_result": m.ftr,
            }
            for m in recent_home_matches
        ],
        "away_team_detailed": [
            {
                "data": str(m.date),
                "home_team": m.home_team,
                "away_team": m.away_team,
                "home_goals": m.fthg,
                "away_goals": m.ftag,
                "final_result": m.ftr,
            }
            for m in recent_away_matches
        ],
    }

    # Return the structured match analysis data as a dictionary
    return {
        "match_info": match_info,
        "standings": {
            "overall": overall_table,
            "home": home_table,
            "away": away_table,
        },
        "averages": averages,
        "recent_form": {
            "home_team": [_match_to_dict(m) for m in recent_home_matches],
            "away_team": [_match_to_dict(m) for m in recent_away_matches],
        },
        "contextual_form": {
            "home_team_home": [_match_to_dict(m) for m in home_context_matches],
            "away_team_away": [_match_to_dict(m) for m in away_context_matches],
        },
        "h2h": [_match_to_dict(m) for m in h2h_matches[:5]],
        "dynamic_averages": dynamic_averages,
        "actual_stats": actual_stats,
        "form": form,
        "h2h_stats": h2h_stats,
        "h2h_last_matches": h2h_last_matches,
    }


# Retrieves the schedule of fixtures for a specific date, grouped by division
def get_schedule_by_date(target_date: date, db: Session) -> dict:
    fixtures = (
        db.query(Fixture)
        .filter(Fixture.date == target_date)
        .order_by(Fixture.div, Fixture.time)
        .all()
    )

    # REPARAȚIA: Ocolim bug-ul SQLite de formatare a datei
    score_map = {}
    home_teams = [f.home_team for f in fixtures]
    
    if home_teams:
        # Luăm meciurile echipelor gazdă fără să filtrăm data în SQL
        played_matches = db.query(Match).filter(Match.home_team.in_(home_teams)).all()
        target_date_str = str(target_date)[:10]
        
        for m in played_matches:
            db_date_str = str(m.date)[:10] if m.date else ""
            # Facem potrivirea exactă în Python (Dată + Echipă Oaspete)
            if db_date_str == target_date_str and m.away_team in [f.away_team for f in fixtures]:
                score_map[(m.home_team, m.away_team)] = (m.fthg, m.ftag)

    grouped: dict[str, list[dict]] = {}
    for f in fixtures:
        score = score_map.get((f.home_team, f.away_team))
        match_entry = {
            "id": f.id,
            "time": str(f.time) if f.time else None,
            "home_team": f.home_team,
            "away_team": f.away_team,
            "homeScore": score[0] if score is not None else None,
            "awayScore": score[1] if score is not None else None,
        }
        grouped.setdefault(f.div, []).append(match_entry)

    competitions = [
        {"div": div, "matches": matches}
        for div, matches in grouped.items()
    ]

    return {
        "date": target_date.isoformat(),
        "competitions": competitions,
    }
