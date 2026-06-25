import sys
import pandas as pd
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # project root
from sqlalchemy.orm import Session
from src.database.models import Match, StandingsHistory, Fixture
from src.python.ds.data_transformer import load_and_combine_csvs, clean_match_data, clean_fixture_data


# Populates the standings history based on match results
def populate_standings_history(session: Session):
    # Fetch all matches ordered by date and time
    matches = (
        session.query(Match)
        .order_by(Match.date.asc(), Match.time.asc())
        .all()
    )

    current_stats = defaultdict(lambda: defaultdict(lambda: {"points": 0, "wins": 0, "draws": 0, "losses": 0}))

    standings_records = []

    # Loop through each match and update the standings based on the result
    for match in matches:
        home_stats = current_stats[match.season][match.home_team]
        away_stats = current_stats[match.season][match.away_team]

        home_record = {
            "match_id": match.id,
            "season": match.season,
            "date": match.date,
            "team_name": match.home_team,
            "points_before_match": home_stats["points"],
            "wins_before_match": home_stats["wins"],
            "draws_before_match": home_stats["draws"],
            "losses_before_match": home_stats["losses"],
        }
        away_record = {
            "match_id": match.id,
            "season": match.season,
            "date": match.date,
            "team_name": match.away_team,
            "points_before_match": away_stats["points"],
            "wins_before_match": away_stats["wins"],
            "draws_before_match": away_stats["draws"],
            "losses_before_match": away_stats["losses"],
        }
        standings_records.append(home_record)
        standings_records.append(away_record)

        # Update points and match counts based on the result
        if match.ftr == "H":
            current_stats[match.season][match.home_team]["points"] += 3
            current_stats[match.season][match.home_team]["wins"] += 1
            current_stats[match.season][match.away_team]["losses"] += 1
        elif match.ftr == "A":
            current_stats[match.season][match.away_team]["points"] += 3
            current_stats[match.season][match.away_team]["wins"] += 1
            current_stats[match.season][match.home_team]["losses"] += 1
        elif match.ftr == "D":
            current_stats[match.season][match.home_team]["points"] += 1
            current_stats[match.season][match.away_team]["points"] += 1
            current_stats[match.season][match.home_team]["draws"] += 1
            current_stats[match.season][match.away_team]["draws"] += 1

    # Batch insert the standings records into the database
    BATCH = 10_000
    for i in range(0, len(standings_records), BATCH):
        session.bulk_insert_mappings(StandingsHistory, standings_records[i:i + BATCH])
        session.flush()

    session.commit()
    print("Standings history populated successfully.")


# Populates the fixtures table based on the provided CSV file
def populate_fixtures(session: Session, file_path: str):
    # Load and clean the fixture data from the CSV file
    df = pd.read_csv(file_path)
    df = clean_fixture_data(df)
    records = df.where(df.notna(), None).to_dict(orient="records")

    # Check for existing fixtures
    existing_fixtures = session.query(Fixture).all()
    existing_map = {
        (f.home_team, f.away_team, f.season, f.date): f
        for f in existing_fixtures
    }

    # Loop through the records and either update existing fixtures or add new ones
    for record in records:
        key = (record["home_team"], record["away_team"], record["season"], record["date"])
        existing = existing_map.get(key)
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
