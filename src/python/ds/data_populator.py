from collections import defaultdict

import pandas as pd
from sqlalchemy.orm import Session

from src.database.models import Match, StandingsHistory, Fixture
from python.ds.data_transformer import load_and_combine_csvs, clean_match_data, clean_fixture_data


def populate_matches(session: Session, file_paths: list):
    df = load_and_combine_csvs(file_paths)
    df = clean_match_data(df)
    records = df.to_dict(orient="records")

    try:
        session.bulk_insert_mappings(Match, records)
        session.commit()
    except Exception:
        session.rollback()
        raise


def populate_standings_history(session: Session):
    matches = (
        session.query(Match)
        .order_by(Match.date.asc(), Match.time.asc())
        .all()
    )

    current_points = defaultdict(lambda: defaultdict(int))

    for match in matches:
        home_pts = current_points[match.season][match.home_team]
        away_pts = current_points[match.season][match.away_team]

        home_record = StandingsHistory(
            match_id=match.id,
            season=match.season,
            date=match.date,
            team_name=match.home_team,
            points_before_match=home_pts,
        )
        away_record = StandingsHistory(
            match_id=match.id,
            season=match.season,
            date=match.date,
            team_name=match.away_team,
            points_before_match=away_pts,
        )
        session.add_all([home_record, away_record])

        if match.ftr == "H":
            current_points[match.season][match.home_team] += 3
        elif match.ftr == "A":
            current_points[match.season][match.away_team] += 3
        elif match.ftr == "D":
            current_points[match.season][match.home_team] += 1
            current_points[match.season][match.away_team] += 1

    session.commit()
    print("Standings history populated successfully.")


def populate_fixtures(session: Session, file_path: str):
    df = pd.read_csv(file_path)
    df = clean_fixture_data(df)
    records = df.to_dict(orient="records")

    for record in records:
        existing = session.query(Fixture).filter_by(
            home_team=record["home_team"],
            away_team=record["away_team"],
            season=record["season"],
            date=record["date"],
        ).first()

        if existing:
            existing.time = record["time"]
            existing.avgh = record["avgh"]
            existing.avgd = record["avgd"]
            existing.avga = record["avga"]
        else:
            fixture = Fixture(**record)
            session.add(fixture)

    session.commit()
    print("Fixtures populated successfully.")
