from datetime import date

from fastapi import HTTPException
from sqlalchemy import text, func
from sqlalchemy.orm import Session

from src.database.models import Match, Fixture, Prediction
from src.api.api_utils import _match_to_dict, calculate_rolling_avg, _row_to_dict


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


def get_match_analysis_data(fixture_id: int, db: Session) -> dict:
    fixture = db.query(Fixture).filter(Fixture.id == fixture_id).first()
    if fixture is None:
        raise HTTPException(status_code=404, detail="Fixture not found")

    prediction = db.query(Prediction).filter(
        Prediction.fixture_id == fixture_id
    ).first()

    payload_value = None
    if prediction is not None:
        payload_value = prediction.payload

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

    mv_columns = [
        "overall_position", "team", "matches_played", "goals_scored",
        "goals_conceded", "points",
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

    mv_rows = db.execute(
        text("SELECT * FROM mv_team_season_stats WHERE season = :season AND div = :div"),
        {"season": season, "div": div},
    ).fetchall()

    mv_data = [_row_to_dict(r, mv_columns) for r in mv_rows]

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

    recent_home_matches = (
        db.query(Match)
        .filter(
            (Match.home_team == home_team) | (Match.away_team == home_team)
        )
        .order_by(Match.date.desc())
        .limit(10)
        .all()
    )
    recent_away_matches = (
        db.query(Match)
        .filter(
            (Match.home_team == away_team) | (Match.away_team == away_team)
        )
        .order_by(Match.date.desc())
        .limit(10)
        .all()
    )

    home_context_matches = (
        db.query(Match)
        .filter(Match.home_team == home_team)
        .order_by(Match.date.desc())
        .limit(10)
        .all()
    )
    away_context_matches = (
        db.query(Match)
        .filter(Match.away_team == away_team)
        .order_by(Match.date.desc())
        .limit(10)
        .all()
    )

    h2h_matches = (
        db.query(Match)
        .filter(
            ((Match.home_team == home_team) & (Match.away_team == away_team))
            | ((Match.home_team == away_team) & (Match.away_team == home_team))
        )
        .order_by(Match.date.desc())
        .limit(5)
        .all()
    )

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

    actual_stats = None
    if fixture.date and fixture.date <= date.today():
        actual_stats_match = (
            db.query(Match)
            .filter(
                Match.home_team == home_team,
                Match.away_team == away_team,
                func.date(Match.date) == fixture.date,
            )
            .first()
        )
        if actual_stats_match:
            actual_stats = _match_to_dict(actual_stats_match) if actual_stats_match else None

    form = {
        "home_team": determine_form(recent_home_matches, home_team),
        "away_team": determine_form(recent_away_matches, away_team),
    }

    h2h_stats = calculate_h2h_stats(h2h_matches, home_team, away_team)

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
        "h2h": [_match_to_dict(m) for m in h2h_matches],
        "dynamic_averages": dynamic_averages,
        "actual_stats": actual_stats,
        "form": form,
        "h2h_stats": h2h_stats,
        "h2h_last_matches": h2h_last_matches,
    }


def get_schedule_by_date(target_date: date, db: Session) -> dict:
    fixtures = (
        db.query(Fixture)
        .filter(Fixture.date == target_date)
        .order_by(Fixture.div, Fixture.time)
        .all()
    )

    grouped: dict[str, list[dict]] = {}
    for f in fixtures:
        match_entry = {
            "id": f.id,
            "time": str(f.time) if f.time else None,
            "home_team": f.home_team,
            "away_team": f.away_team,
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
