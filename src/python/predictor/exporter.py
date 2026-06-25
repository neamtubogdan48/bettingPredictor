import json
import numpy as np
import pandas as pd
from datetime import date, datetime
from typing import Optional, Union
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session
from src.database.models import Match, StandingsHistory, Fixture, Prediction
from src.python.ds.feature_engineering import build_feature_row, calculate_team_form, _safe_int
from src.python.predictor.inference import InferenceEngine
from src.python.predictor.market_compiler import MarketCompiler


# Class to hold match data for feature building
class _MatchProxy:
    __slots__ = (
        "id", "home_team", "away_team", "date", "div", "season",
        "avgh", "avgd", "avga", "avg_over25", "avg_under25",
        "fthg", "ftag", "hthg", "htag", "ftr", "htr",
        "home_shots", "away_shots", "hst", "ast", "hc", "ac",
        "hy", "ay", "hr", "ar", "hf", "af",
    )

    def __init__(
        self,
        match_id,
        home_team: str,
        away_team: str,
        date: date,
        div: str,
        season: str,
        avgh: Optional[float] = None,
        avgd: Optional[float] = None,
        avga: Optional[float] = None,
        avg_over25: Optional[float] = None,
        avg_under25: Optional[float] = None,
    ):
        self.id = match_id
        self.home_team = home_team
        self.away_team = away_team
        self.date = date
        self.div = div
        self.season = season
        self.avgh = avgh
        self.avgd = avgd
        self.avga = avga
        self.avg_over25 = avg_over25
        self.avg_under25 = avg_under25
        self.fthg = None
        self.ftag = None
        self.hthg = None
        self.htag = None
        self.ftr = None
        self.htr = None
        self.home_shots = None
        self.away_shots = None
        self.hst = None
        self.ast = None
        self.hc = None
        self.ac = None
        self.hy = None
        self.ay = None
        self.hr = None
        self.ar = None
        self.hf = None
        self.af = None


# Class to export predictions
class WebExporter:
    def __init__(self, engine: InferenceEngine, db: Session):
        self.engine: InferenceEngine = engine
        self.db: Session = db
        self._standings_cache: dict[tuple, Optional[int]] = {}
        self._team_matches_cache: dict[str, list[Match]] = {}
        self._league_avg_cache: dict[tuple, tuple[dict, dict]] = {}
        self._team_form_cache: dict[tuple, Optional[dict]] = {}
        self._preload_caches()

    # Preload caches for matches and standings to optimize feature building
    def _preload_caches(self):
        matches = (
            self.db.query(Match)
            .order_by(Match.date.asc(), Match.time.asc())
            .all()
        )
        for m in matches:
            self._team_matches_cache.setdefault(m.home_team, []).append(m)
            self._team_matches_cache.setdefault(m.away_team, []).append(m)

        all_standings = self.db.query(StandingsHistory).all()
        for sh in all_standings:
            self._standings_cache[(sh.match_id, sh.team_name)] = sh.points_before_match

    # Determine the season string based on the date of the match
    @staticmethod
    def _extract_season_from_date(dt: date) -> str:
        if dt.month >= 7:
            return f"{dt.year}/{dt.year + 1}"
        return f"{dt.year - 1}/{dt.year}"

    # Calculate the average statistics for a league up to a given date
    def _calculate_live_league_avg(
        self, div: str, season: str, current_date: date
    ) -> tuple[dict, dict]:
        cache_key = (div, season, current_date)
        if cache_key in self._league_avg_cache:
            return self._league_avg_cache[cache_key]

        # Fetch all matches in the specified division and season that occurred before the current date
        matches = (
            self.db.query(Match)
            .filter(
                Match.div == div,
                Match.season == season,
                Match.date < current_date,
            )
            .all()
        )

        if not matches:
            empty = {
                "goals": 0.0,
                "corners": 0.0,
                "cards": 0.0,
                "shots": 0.0,
                "shots_target": 0.0,
                "fouls": 0.0,
                "1h_goals": 0.0,
                "2h_goals": 0.0,
            }
            result = (dict(empty), dict(empty))
            self._league_avg_cache[cache_key] = result
            return result

        n = len(matches)

        # Calculate the average statistics for home and away teams
        home_avg = {
            "goals": sum((m.fthg or 0) for m in matches) / n,
            "corners": sum((m.hc or 0) for m in matches) / n,
            "cards": sum((m.hy or 0) + (m.hr or 0) * 2 for m in matches) / n,
            "shots": sum((m.home_shots or 0) for m in matches) / n,
            "shots_target": sum((m.hst or 0) for m in matches) / n,
            "fouls": sum((m.hf or 0) for m in matches) / n,
            "1h_goals": sum((m.hthg or 0) for m in matches) / n,
            "2h_goals": sum(((m.fthg or 0) - (m.hthg or 0)) for m in matches) / n,
        }

        away_avg = {
            "goals": sum((m.ftag or 0) for m in matches) / n,
            "corners": sum((m.ac or 0) for m in matches) / n,
            "cards": sum((m.ay or 0) + (m.ar or 0) * 2 for m in matches) / n,
            "shots": sum((m.away_shots or 0) for m in matches) / n,
            "shots_target": sum((m.ast or 0) for m in matches) / n,
            "fouls": sum((m.af or 0) for m in matches) / n,
            "1h_goals": sum((m.htag or 0) for m in matches) / n,
            "2h_goals": sum(((m.ftag or 0) - (m.htag or 0)) for m in matches) / n,
        }

        # Store the calculated averages in the cache and return them
        result = (home_avg, away_avg)
        self._league_avg_cache[cache_key] = result
        return result

    # Lookup match metadata from the database based on match_id
    def _lookup_match_metadata(self, match_id) -> Optional[dict]:
        try:
            mid = int(match_id)
        except (ValueError, TypeError):
            return None
        db_match = self.db.query(Match).filter(Match.id == mid).first()
        if db_match is None:
            return None
        return {
            "home_team": db_match.home_team,
            "away_team": db_match.away_team,
            "div": db_match.div,
            "date": db_match.date,
        }

    # Parse a raw date input into a date object
    @staticmethod
    def _parse_date(raw_date) -> Optional[date]:
        if raw_date is None:
            return None
        if isinstance(raw_date, pd.Timestamp):
            return raw_date.date()
        if isinstance(raw_date, (date,)):
            return raw_date
        if isinstance(raw_date, str):
            raw_date = raw_date.strip()
            if not raw_date:
                return None
            for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y"):
                try:
                    return datetime.strptime(raw_date, fmt).date()
                except ValueError:
                    continue
            return pd.to_datetime(raw_date).date()
        return pd.to_datetime(raw_date).date()

    # Save the calculated team form in a cache to avoid redundant calculations
    def _memoized_team_form(
        self, team_name: str, current_date: date, is_home: bool,
        team_past_matches: dict, standings_cache: dict,
        n_matches: int = 5, decay_rate: float = 0.05,
    ) -> Optional[dict]:
        cache_key = (team_name, current_date, is_home)
        if cache_key not in self._team_form_cache:
            self._team_form_cache[cache_key] = calculate_team_form(
                team_name, current_date, is_home,
                team_past_matches, standings_cache,
                n_matches, decay_rate,
            )
        return self._team_form_cache[cache_key]

    # Build live features for a given fixture row and division
    def _build_live_features(self, fixture_row: dict, div: str) -> Optional[dict]:
        raw_date = fixture_row.get("date") or fixture_row.get("Date")
        dt = self._parse_date(raw_date)
        if dt is None:
            raise ValueError(f"Missing or unparseable date for row: match_id={fixture_row.get('match_id')}")

        # Extract the season based on the date of the match
        season = self._extract_season_from_date(dt)
        league_h_avg, league_a_avg = self._calculate_live_league_avg(
            div, season, dt
        )

        # Create a league stats cache for the current division and season
        league_stats_cache = {
            (div, season): {
                "h_avg": league_h_avg["goals"],
                "a_avg": league_a_avg["goals"],
            }
        }

        match_id = fixture_row.get("match_id", id(fixture_row))
        home_team = str(fixture_row.get("home_team") or "")
        away_team = str(fixture_row.get("away_team") or "")

        # Create a match proxy object to hold the relevant match data for feature building
        proxy = _MatchProxy(
            match_id=match_id,
            home_team=home_team,
            away_team=away_team,
            date=dt,
            div=div,
            season=season,
            avgh=fixture_row.get("avgh"),
            avgd=fixture_row.get("avgd"),
            avga=fixture_row.get("avga"),
            avg_over25=fixture_row.get("avg_over25"),
            avg_under25=fixture_row.get("avg_under25"),
        )

        # Build the feature row
        feature_row = build_feature_row(
            proxy, self._standings_cache, self._team_matches_cache, league_stats_cache,
            form_calculator=self._memoized_team_form,
        )

        if feature_row is None:
            return None

        # Extract the features from the feature row
        features = {k: feature_row[k] for k in self.engine._feature_names if k in feature_row}
        return features

    # Generate a JSON payload for the given fixtures DataFrame
    def generate_json_payload(self, fixtures_df: pd.DataFrame) -> dict:
        self._team_form_cache.clear()
        payload: dict = {}

        row_contexts: list[dict] = []
        fixture_keys: list[tuple] = []
        all_features: list[dict] = []

        # Iterate over each row in the fixtures DataFrame
        for idx, row in fixtures_df.iterrows():
            row_dict = row.to_dict()

            # Extract essential metadata from the row
            match_id = str(row_dict.get("match_id", f"fixture_{idx}"))

            home_team = row_dict.get("home_team") or row_dict.get("HomeTeam")
            away_team = row_dict.get("away_team") or row_dict.get("AwayTeam")
            div = row_dict.get("div") or row_dict.get("Div")
            raw_date = row_dict.get("date") or row_dict.get("Date")

            # If any of the essential metadata is missing, attempt to look it up from the database
            if not home_team or not away_team or not div:
                db_meta = self._lookup_match_metadata(match_id)
                if db_meta:
                    if not home_team:
                        home_team = db_meta["home_team"]
                    if not away_team:
                        away_team = db_meta["away_team"]
                    if not div:
                        div = db_meta["div"]
                    if raw_date is None and db_meta.get("date"):
                        raw_date = db_meta["date"]

            # If the date is still missing, attempt to parse it from the row data
            if raw_date is None:
                dt = self._parse_date(row_dict.get("date") or row_dict.get("Date"))
                if dt is not None:
                    raw_date = dt

            # If any of the essential metadata is still missing, skip this row
            meta: dict = {}
            for col, val in [("home_team", home_team), ("away_team", away_team),
                             ("date", raw_date), ("div", div)]:
                if val is not None:
                    meta[col] = str(val)

            # Ensure that the essential metadata is present in the row dictionary
            row_dict["home_team"] = home_team or ""
            row_dict["away_team"] = away_team or ""
            row_dict["div"] = div or ""
            if raw_date is not None:
                row_dict["date"] = raw_date

            # Build the live features for the current row
            features = self._build_live_features(row_dict, div or "")
            if features is None:
                print(f"  SKIP {match_id}: insufficient history for form calculation")
                row_contexts.append({
                    "match_id": match_id,
                    "meta": meta,
                    "features": None,
                    "home_team": home_team,
                    "away_team": away_team,
                    "raw_date": raw_date,
                })
                continue

            all_features.append(features)

            # Determine the season key based on the parsed date and store fixture keys for database lookup
            parsed_date = self._parse_date(raw_date)
            season_key = None
            if parsed_date is not None and home_team and away_team:
                if parsed_date.month >= 7:
                    season_key = f"{parsed_date.year}/{parsed_date.year + 1}"
                else:
                    season_key = f"{parsed_date.year - 1}/{parsed_date.year}"
                fixture_keys.append((home_team, away_team, season_key, parsed_date))

            # Store the row context in the payload
            row_contexts.append({
                "match_id": match_id,
                "meta": meta,
                "features": features,
                "home_team": home_team,
                "away_team": away_team,
                "raw_date": raw_date,
                "parsed_date": parsed_date,
                "season_key": season_key,
            })

        fixture_lookup: dict[tuple, Fixture] = {}
        pred_lookup: dict[int, Prediction] = {}

        # If fixture keys are available, query the database for existing fixtures and predictions
        if fixture_keys:
            conditions = []
            for h, a, s, d in fixture_keys:
                # Build conditions to match fixtures based on home team, away team, season, and date
                conditions.append(
                    and_(
                        Fixture.home_team == h,
                        Fixture.away_team == a,
                        Fixture.season == s,
                        Fixture.date == d,
                    )
                )
            
            # Query the database for fixtures matching the built conditions and store them
            fixtures = self.db.query(Fixture).filter(or_(*conditions)).all()
            for f in fixtures:
                fixture_lookup[(f.home_team, f.away_team, f.season, f.date)] = f

            # Fetch predictions for the retrieved fixtures and build a lookup dictionary
            fixture_ids = [f.id for f in fixtures]
            if fixture_ids:
                predictions = self.db.query(Prediction).filter(
                    Prediction.fixture_id.in_(fixture_ids)
                ).all()
                pred_lookup = {p.fixture_id: p for p in predictions}

        # Perform inference using the engine on all the built features
        inference_results = self.engine.predict_matches(all_features) if all_features else []

        result_idx = 0
        # Iterate over the row contexts and inference results to build the final payload
        for ctx in row_contexts:
            match_id = ctx["match_id"]

            # If features are missing, skip this row
            if ctx["features"] is None:
                continue

            # Retrieve the corresponding inference result for the current row context
            ir = inference_results[result_idx]
            result_idx += 1

            # Compile the market predictions using the MarketCompiler
            compiler = MarketCompiler(ir)
            markets = compiler.compile_all_markets()

            # Build the entry for the payload
            entry = {
                "metadata": ctx["meta"],
                "expected_metrics": ir["lambda"],
                "markets": markets,
            }

            # Extract additional context information for database operations
            home_team = ctx["home_team"]
            away_team = ctx["away_team"]
            parsed_date = ctx["parsed_date"]
            season_key = ctx["season_key"]

            # Update or insert the prediction into the database if the season key is available
            if season_key is not None:
                fixture = fixture_lookup.get((home_team, away_team, season_key, parsed_date))
                if fixture:
                    pred = pred_lookup.get(fixture.id)
                    if pred:
                        pred.payload = self._sanitize(entry)
                    else:
                        self.db.add(Prediction(
                            fixture_id=fixture.id,
                            payload=self._sanitize(entry),
                        ))
            
            # Store the entry in the payload dictionary using the match_id as the key
            payload[match_id] = entry

        self.db.commit()
        return self._sanitize(payload)

    # Save the generated JSON payload to a file
    def save_payload(self, fixtures_df: pd.DataFrame, output_path: str = "predictions_payload.json"):
        payload = self.generate_json_payload(fixtures_df)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)

        return output_path

    # Sanitize the object for JSON serialization, converting numpy and pandas types to native Python types
    @staticmethod
    def _sanitize(obj):
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj)
        if isinstance(obj, (np.bool_,)):
            return bool(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        if isinstance(obj, pd.Timestamp):
            return str(obj)
        if isinstance(obj, dict):
            return {k: WebExporter._sanitize(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [WebExporter._sanitize(v) for v in obj]
        return obj
