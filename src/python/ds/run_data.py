import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3])) 

from turtle import pd

from src.database.session import get_engine, get_session_factory
from src.database.views import create_materialized_views, refresh_views
from src.database.models import Base, Match, StandingsHistory
from src.python.ds.data_loader import download_latest_data, get_all_historical_csvs
from src.python.ds.data_transformer import load_and_combine_csvs, clean_match_data
from src.python.ds.data_populator import populate_standings_history, populate_fixtures
from src.python.ds.feature_engineering import generate_ml_dataset

# Main function to run the entire data processing pipeline
def run_pipeline(season_code: str = "1617", base_dir: str = "data"):
    print("Phase 0: Downloading latest data...")
    download_latest_data(season_code=season_code, base_dir=base_dir)

    print("\nPhase 1.A: Initializing Database")
    engine = get_engine()
    Base.metadata.create_all(engine)
    SessionLocal = get_session_factory()
    session = SessionLocal()

    try:
        print("\nPhase 1.B: Transform Pipeline")
        csv_files = get_all_historical_csvs(base_dir=base_dir)
        raw_df = load_and_combine_csvs(csv_files)
        clean_df = clean_match_data(raw_df)

        print("\nPhase 1.C - Part 1: Load Matches ")
        
        raw_records = clean_df.to_dict(orient="records")

        records = [
            {k: (None if v != v else v) for k, v in row.items()}
            for row in raw_records
        ]

        del raw_df, clean_df, raw_records

        try:
            session.query(StandingsHistory).delete()
            session.query(Match).delete()
            session.bulk_insert_mappings(Match, records)
            session.commit()
        except Exception:
            session.rollback()
            raise

        print("\nPhase 1.C - Part 2: Generating Standings History")
        populate_standings_history(session)

        print("\nPhase 1.D: Populating Upcoming Fixtures")
        fixtures_path = os.path.join(base_dir, "fixtures.csv")
        if os.path.exists(fixtures_path):
            populate_fixtures(session, fixtures_path)
        else:
            print(f"Warning: {fixtures_path} not found. Skipping fixture population.")
            
        print("\nPhase 1.E: Creating and Refreshing Materialized Views")
        create_materialized_views(engine)
        refresh_views(session)

        print("\nPhase 2: Feature Engineering & Dataset Generation")
        generate_ml_dataset(session)


    finally:
        session.close()


if __name__ == "__main__":
    run_pipeline()
