import json
import os
import sys

import pandas as pd
from sqlalchemy.orm import sessionmaker

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from src.database.models import engine as db_engine
from src.python.predictor.inference import InferenceEngine
from src.python.predictor.exporter import WebExporter


if __name__ == "__main__":
    SessionLocal = sessionmaker(bind=db_engine)

    csv_path = sys.argv[1] if len(sys.argv) > 1 else "data/fixtures.csv"

    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Production fixtures file not found: {csv_path}")

    df = pd.read_csv(csv_path)
    fixtures_df = df.copy()
    print(f"Loaded {len(fixtures_df)} fixtures from {csv_path}")

    engine = InferenceEngine()
    db_session = SessionLocal()
    try:
        exporter = WebExporter(engine, db_session)
        output = exporter.save_payload(fixtures_df, output_path="data/predictions_payload.json")

        file_size = os.path.getsize(output)
        print(f"Predictions payload saved to {output} ({file_size:,} bytes, {len(fixtures_df)} matches)")

    finally:
        db_session.close()
