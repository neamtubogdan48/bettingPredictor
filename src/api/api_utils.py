from src.database.models import Match


# Match to dict conversion for API response
def _match_to_dict(m: Match) -> dict:
    return {
        "id": m.id,
        "div": m.div,
        "season": m.season,
        "date": str(m.date) if m.date else None,
        "time": str(m.time) if m.time else None,
        "home_team": m.home_team,
        "away_team": m.away_team,
        "fthg": m.fthg,
        "ftag": m.ftag,
        "hthg": m.hthg,
        "htag": m.htag,
        "ftr": m.ftr,
        "htr": m.htr,
        "home_shots": m.home_shots,
        "away_shots": m.away_shots,
        "hst": m.hst,
        "ast": m.ast,
        "hc": m.hc,
        "ac": m.ac,
        "hf": m.hf,
        "af": m.af,
        "hy": m.hy,
        "ay": m.ay,
        "hr": m.hr,
        "ar": m.ar,
    }


# Match to dict conversion for rolling averages calculation
def _match_rolling_values(m: Match, team_name: str) -> dict:
    is_home = m.home_team == team_name
    goals_scored = (m.fthg if is_home else m.ftag) or 0
    goals_conceded = (m.ftag if is_home else m.fthg) or 0
    shots = (m.home_shots if is_home else m.away_shots) or 0
    shots_target = (m.hst if is_home else m.ast) or 0
    corners = (m.hc if is_home else m.ac) or 0
    fouls = (m.hf if is_home else m.af) or 0
    cards = ((m.hy or 0) + (m.hr or 0) * 2) if is_home else ((m.ay or 0) + (m.ar or 0) * 2)
    return {
        "goals_scored": goals_scored,
        "goals_conceded": goals_conceded,
        "shots": shots,
        "shots_target": shots_target,
        "corners": corners,
        "fouls": fouls,
        "cards": cards,
    }


# Calculate rolling averages for a team over the last N matches
def calculate_rolling_avg(matches: list, team_name: str, limit: int = 5) -> dict:
    subset = matches[:limit]
    n = len(subset)
    if n == 0:
        return {
            "matches_used": 0,
            "goals_scored": None,
            "goals_conceded": None,
            "shots": None,
            "shots_target": None,
            "corners": None,
            "fouls": None,
            "cards": None,
        }

    totals = {"goals_scored": 0, "goals_conceded": 0, "shots": 0,
              "shots_target": 0, "corners": 0, "fouls": 0, "cards": 0}
    for m in subset:
        vals = _match_rolling_values(m, team_name)
        for k in totals:
            totals[k] += vals[k]

    return {
        "matches_used": n,
        "goals_scored": round(totals["goals_scored"] / n, 2),
        "goals_conceded": round(totals["goals_conceded"] / n, 2),
        "shots": round(totals["shots"] / n, 2),
        "shots_target": round(totals["shots_target"] / n, 2),
        "corners": round(totals["corners"] / n, 2),
        "fouls": round(totals["fouls"] / n, 2),
        "cards": round(totals["cards"] / n, 2),
    }


# Convert a database row to a dictionary using specified column names
def _row_to_dict(row, columns: list) -> dict:
    return {col: row[i] for i, col in enumerate(columns)}