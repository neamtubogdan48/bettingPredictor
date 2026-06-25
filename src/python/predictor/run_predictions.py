import json
import os
import sys
import pandas as pd
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # project root
from src.database.session import get_session_factory
from src.database.models import Fixture
from src.python.predictor.inference import InferenceEngine
from src.python.predictor.exporter import WebExporter


if __name__ == "__main__":
    SessionLocal = get_session_factory()

    fetch_all = False 
    output_path = "data/predictions_payload.json"

    # Initialize inference engine and database session
    engine = InferenceEngine()
    db_session = SessionLocal()
    try:
        # Load fixtures from database
        query = db_session.query(Fixture)
        if not fetch_all:
            query = query.filter(Fixture.date >= date.today())

        fixtures = query.order_by(Fixture.date.asc()).all()
        print(f"Loaded {len(fixtures)} fixtures from database"
              + (" (All fixtures)" if fetch_all else ""))

        if not fixtures:
            print("No fixtures found. Exiting.")
            sys.exit(0)

        # Transform ORM results to DataFrame
        rows = [
            {
                "match_id": str(f.id),
                "home_team": f.home_team,
                "away_team": f.away_team,
                "date": f.date,
                "div": f.div,
            }
            for f in fixtures
        ]
        fixtures_df = pd.DataFrame(rows)

        # Run predictions
        exporter = WebExporter(engine, db_session)
        output = exporter.save_payload(fixtures_df, output_path=output_path)

        file_size = os.path.getsize(output)
        print(f"Predictions payload saved to {output} ({file_size:,} bytes, {len(fixtures_df)} matches)")

    finally:
        db_session.close()
