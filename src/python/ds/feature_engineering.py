import math
import os
import pandas as pd
from datetime import date
from typing import Optional
from sqlalchemy.orm import Session
from tqdm import tqdm
from collections import defaultdict
from src.database.models import Match, StandingsHistory


_RESULT_MAP = {"H": "1", "D": "X", "A": "2"}


# Helper function to safely convert None values to 0 for integer fields
def _safe_int(val):
    return val if val is not None else 0


# Function to extract target variables from a Match object
def extract_targets(match: Match) -> dict:
    ftr = _RESULT_MAP.get(match.ftr)
    htr = _RESULT_MAP.get(match.htr)
    ht_ft = f"{htr}/{ftr}" if htr and ftr else None
    btts = 1 if (match.fthg and match.ftag and match.fthg > 0 and match.ftag > 0) else 0
    
    fthg = _safe_int(match.fthg)
    ftag = _safe_int(match.ftag)
    hthg = _safe_int(match.hthg)
    htag = _safe_int(match.htag)
    home_shots = _safe_int(match.home_shots)
    away_shots = _safe_int(match.away_shots)
    hst = _safe_int(match.hst)
    ast = _safe_int(match.ast)
    hc = _safe_int(match.hc)
    ac = _safe_int(match.ac)
    hy = _safe_int(match.hy)
    ay = _safe_int(match.ay)
    hr = _safe_int(match.hr)
    ar = _safe_int(match.ar)
    hf = _safe_int(match.hf)
    af = _safe_int(match.af)

    home_2h_goals = fthg - hthg
    away_2h_goals = ftag - htag
    home_cards = hy + hr * 2
    away_cards = ay + ar * 2

    return {
        "target_ftr": ftr,
        "target_htr": htr,
        "target_ht_ft": ht_ft,
        "target_btts": btts,
        "target_total_goals": fthg + ftag,
        "target_1h_goals": hthg + htag,
        "target_2h_goals": home_2h_goals + away_2h_goals,
        "target_total_corners": hc + ac,
        "target_total_cards": home_cards + away_cards,
        "target_total_shots": home_shots + away_shots,
        "target_total_corners": hc + ac,
        "target_total_cards": home_cards + away_cards,
        "target_total_shots_target": hst + ast,
        "target_total_fouls": hf + af,
        "target_home_goals": fthg,
        "target_away_goals": ftag,
        "target_home_1h_goals": hthg,
        "target_away_1h_goals": htag,
        "target_home_2h_goals": home_2h_goals,
        "target_away_2h_goals": away_2h_goals,
        "target_home_corners": hc,
        "target_away_corners": ac,
        "target_home_cards": home_cards,
        "target_away_cards": away_cards,
        "target_home_shots": home_shots,
        "target_away_shots": away_shots,
        "target_home_shots_target": hst,
        "target_away_shots_target": ast,
        "target_home_fouls": hf,
        "target_away_fouls": af,
    }


# Function to extract team statistics from a Match object for a given team
def _team_stats(match: Match, team_name: str) -> dict:
    if match.home_team == team_name:
        return {
            "goals_scored": _safe_int(match.fthg),
            "goals_conceded": _safe_int(match.ftag),
            "shots": _safe_int(match.home_shots),
            "shots_target": _safe_int(match.hst),
            "corners": _safe_int(match.hc),
            "fouls": _safe_int(match.hf),
            "cards": _safe_int(match.hy) + _safe_int(match.hr) * 2,
            "win": 1 if match.ftr == "H" else 0,
            "draw": 1 if match.ftr == "D" else 0,
            "loss": 1 if match.ftr == "A" else 0,
            "btts": 1 if (_safe_int(match.fthg) > 0 and _safe_int(match.ftag) > 0) else 0,
            "opponent": match.away_team,
        }
    return {
        "goals_scored": _safe_int(match.ftag),
        "goals_conceded": _safe_int(match.fthg),
        "shots": _safe_int(match.away_shots),
        "shots_target": _safe_int(match.ast),
        "corners": _safe_int(match.ac),
        "fouls": _safe_int(match.af),
        "cards": _safe_int(match.ay) + _safe_int(match.ar) * 2,
        "win": 1 if match.ftr == "A" else 0,
        "draw": 1 if match.ftr == "D" else 0,
        "loss": 1 if match.ftr == "H" else 0,
        "btts": 1 if (_safe_int(match.fthg) > 0 and _safe_int(match.ftag) > 0) else 0,
        "opponent": match.home_team,
    }


# Function to calculate the form of a team based on its past matches
def calculate_team_form(
    team_name: str,
    current_date: date,
    is_home: bool,
    team_past_matches: dict,
    standings_cache: dict,
    n_matches: int = 5,
    decay_rate: float = 0.05,
) -> Optional[dict]:
    past_matches = team_past_matches.get(team_name, [])
    past_matches = sorted(past_matches, key=lambda m: m.date, reverse=True)[:n_matches]

    # If there are fewer than 3 past matches, return None to indicate insufficient data
    if len(past_matches) < 3:
        return None

    last_match = past_matches[0]
    rest_days = min((current_date - last_match.date).days, 30)

    prefix = "home" if is_home else "away"

    metric_sums = {}
    alpha_sum = 0.0

    # Calculate weighted sums of metrics using exponential decay based on the number of days since each match
    for match in past_matches:
        stats = _team_stats(match, team_name)
        opponent = stats.pop("opponent")

        opp_points = standings_cache.get((match.id, opponent))
        if opp_points is None:
            opp_points = 0

        days_diff = (current_date - match.date).days
        alpha = math.exp(-decay_rate * days_diff) * (opp_points + 1)
        alpha_sum += alpha

        for key, value in stats.items():
            metric_sums[key] = metric_sums.get(key, 0.0) + value * alpha

    # Calculate the average of each metric by dividing the weighted sum by the total alpha sum
    result = {f"{prefix}_rest_days": rest_days}
    for key, weighted_sum in metric_sums.items():
        result[f"{prefix}_avg_{key}"] = weighted_sum / alpha_sum if alpha_sum else 0.0

    return result


# Function to build a feature row for a given match, including team form and league statistics
def build_feature_row(
    match: Match,
    standings_cache: dict,
    team_past_matches: dict,
    league_stats_cache: dict,
    form_calculator=None,
) -> Optional[dict]:
    if form_calculator is None:
        form_calculator = calculate_team_form
    home_form = form_calculator(
        match.home_team, match.date, True,
        team_past_matches, standings_cache,
    )
    away_form = form_calculator(
        match.away_team, match.date, False,
        team_past_matches, standings_cache,
    )

    if home_form is None or away_form is None:
        return None

    rest_days_margin = home_form["home_rest_days"] - away_form["away_rest_days"]

    # Calculate league averages for home and away goals
    league_stats = league_stats_cache.get((match.div, match.season), {})
    raw_h_avg = float(league_stats.get("h_avg", 1.0))
    raw_a_avg = float(league_stats.get("a_avg", 1.0))

    league_h_avg = raw_h_avg if raw_h_avg > 0 else 1.0
    league_a_avg = raw_a_avg if raw_a_avg > 0 else 1.0

    # Calculate attack and defense strengths for both home and away teams
    home_attack_strength = home_form["home_avg_goals_scored"] / league_h_avg
    home_defense_strength = home_form["home_avg_goals_conceded"] / league_a_avg
    away_attack_strength = away_form["away_avg_goals_scored"] / league_a_avg
    away_defense_strength = away_form["away_avg_goals_conceded"] / league_h_avg

    odds_fields = [
        "avgh", "avgd", "avga", "avg_over25", "avg_under25"
    ]
    market_data = {}
    
    # Extract betting odds data from the match object
    for field in odds_fields:
        val = getattr(match, field, None)
        market_data[field] = val if val is not None else 0.0

    # Retrieve points for home and away teams from the standings cache
    home_pts = standings_cache.get((match.id, match.home_team))
    if home_pts is None:
        home_pts = 0
    away_pts = standings_cache.get((match.id, match.away_team))
    if away_pts is None:
        away_pts = 0
    points_delta = home_pts - away_pts

    row = {"match_id": match.id, "date": match.date, "div": match.div}

    row["rest_days_margin"] = rest_days_margin
    row["league_h_avg"] = league_h_avg
    row["league_a_avg"] = league_a_avg
    row["home_attack_strength"] = home_attack_strength
    row["home_defense_strength"] = home_defense_strength
    row["away_attack_strength"] = away_attack_strength
    row["away_defense_strength"] = away_defense_strength

    row.update(home_form)
    row.update(away_form)
    row.update(market_data)

    row["points_delta"] = points_delta
    row["home_points"] = home_pts
    row["away_points"] = away_pts

    row.update(extract_targets(match))

    return row


# Function to generate the final machine learning dataset by processing all matches and extracting features
def generate_ml_dataset(session: Session, output_csv: str = "data/final_ml_dataset.csv"):
    # Query all matches from the database, ordered by date and time
    matches = (
        session.query(Match)
        .order_by(Match.date.asc(), Match.time.asc())
        .all()
    )
    
    # Build a cache of standings history for quick access to points before each match
    all_standings = session.query(StandingsHistory).all()
    standings_cache = {}
    for sh in all_standings:
        standings_cache[(sh.match_id, sh.team_name)] = sh.points_before_match

    team_past_matches = defaultdict(list)

    # Build a cache of league statistics for each division and season
    league_stats_cache = {}
    div_season_groups = {}
    for m in matches:
        key = (m.div, m.season)
        div_season_groups.setdefault(key, []).append(m)
    for (div, season), group_matches in div_season_groups.items():
        h_goals = [m.fthg for m in group_matches if m.fthg is not None]
        a_goals = [m.ftag for m in group_matches if m.ftag is not None]
        league_stats_cache[(div, season)] = {
            "h_avg": sum(h_goals) / len(h_goals) if h_goals else 1.0,
            "a_avg": sum(a_goals) / len(a_goals) if a_goals else 1.0,
        }

    # Iterate through each match and build feature rows, updating past matches for each team
    rows = []
    for match in tqdm(matches, desc="Building feature rows"):
        row = build_feature_row(
            match, standings_cache, team_past_matches, league_stats_cache
        )
        if row is not None:
            rows.append(row)
        team_past_matches[match.home_team].append(match)
        team_past_matches[match.away_team].append(match)

    # Convert the list of feature rows into a pandas DataFrame
    df = pd.DataFrame(rows)

    # Save the DataFrame to a CSV file, creating directories if necessary
    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
    df.to_csv(output_csv, index=False)

    print(f"Dataset shape: {df.shape}")
    print(f"ML dataset saved successfully to {output_csv}.")
