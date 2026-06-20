import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from sqlalchemy.orm import sessionmaker

from database.views import create_materialized_views, refresh_views
from database.models import Base, engine, Match, StandingsHistory
from python.ds.data_loader import download_latest_data, get_all_historical_csvs
from python.ds.data_transformer import load_and_combine_csvs, clean_match_data
from python.ds.data_populator import populate_standings_history, populate_fixtures
from python.ds.feature_engineering import generate_ml_dataset


def run_pipeline(season_code: str = "2526", base_dir: str = "data"):
    print("Phase 0: Downloading latest data...")
    download_latest_data(season_code=season_code, base_dir=base_dir)

    print("\nPhase 1.A: Initializing Database")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    try:
        print("\nPhase 1.B: Transform Pipeline")
        csv_files = get_all_historical_csvs(base_dir=base_dir)
        raw_df = load_and_combine_csvs(csv_files)
        clean_df = clean_match_data(raw_df)

        print("\nPhase 1.C - Part 1: Load Matches ")
        records = clean_df.to_dict(orient="records")

        session.query(StandingsHistory).delete()
        session.query(Match).delete()
        session.commit()

        try:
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
