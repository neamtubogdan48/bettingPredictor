import os
from sqlalchemy import create_engine, Column, Integer, String, Date, Time, Float, ForeignKey, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:1234@localhost:5432/bettingPredictor")
engine = create_engine(DB_URL)


class Match(Base):
    __tablename__ = "matches"

    id = Column(Integer, primary_key=True)

    div = Column(String, nullable=False)
    season = Column(String, nullable=False)
    date = Column(Date, nullable=False)
    time = Column(Time, nullable=True)
    home_team = Column(String, nullable=False)
    away_team = Column(String, nullable=False)

    fthg = Column(Integer, nullable=True)
    ftag = Column(Integer, nullable=True)
    hthg = Column(Integer, nullable=True)
    htag = Column(Integer, nullable=True)
    ftr = Column(String, nullable=True)
    htr = Column(String, nullable=True)

    hs = Column(Integer, nullable=True)
    as_shots = Column("as_shots", Integer, nullable=True)
    hst = Column(Integer, nullable=True)
    ast = Column(Integer, nullable=True)
    hf = Column(Integer, nullable=True)
    af = Column(Integer, nullable=True)
    hc = Column(Integer, nullable=True)
    ac = Column(Integer, nullable=True)
    hy = Column(Integer, nullable=True)
    ay = Column(Integer, nullable=True)
    hr = Column(Integer, nullable=True)
    ar = Column(Integer, nullable=True)

    avgh = Column(Float, nullable=True)
    avgd = Column(Float, nullable=True)
    avga = Column(Float, nullable=True)
    avg_over25 = Column(Float, nullable=True)
    avg_under25 = Column(Float, nullable=True)

    standings = relationship("StandingsHistory", back_populates="match")
    
    __table_args__ = (
        Index("idx_match_date_time", "date", "time"),
        Index("idx_match_home_team", "home_team"),
        Index("idx_match_away_team", "away_team"),
    )


class StandingsHistory(Base):
    __tablename__ = "standings_history"

    id = Column(Integer, primary_key=True)

    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False)

    season = Column(String, nullable=False)
    date = Column(Date, nullable=False)
    team_name = Column(String, nullable=False)

    points_before_match = Column(Integer, nullable=True)

    match = relationship("Match", back_populates="standings")

    __table_args__ = (
        Index("idx_standings_match_team", "match_id", "team_name"),
    )


class Fixture(Base):
    __tablename__ = "fixtures"

    id = Column(Integer, primary_key=True)

    date = Column(Date, nullable=False)
    time = Column(Time, nullable=True)
    home_team = Column(String, nullable=False)
    away_team = Column(String, nullable=False)
    div = Column(String, nullable=False)
    season = Column(String, nullable=False)

    avgh = Column(Float, nullable=True)
    avgd = Column(Float, nullable=True)
    avga = Column(Float, nullable=True)

    predictions = relationship("Prediction", back_populates="fixture")

    __table_args__ = (
        UniqueConstraint("home_team", "away_team", "season", "date"),
        Index("idx_fixture_date", "date"),
        Index("idx_fixture_home_team", "home_team"),
        Index("idx_fixture_away_team", "away_team"),
    )


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True)

    fixture_id = Column(Integer, ForeignKey("fixtures.id"), nullable=False)
    payload = Column(JSONB, nullable=False)

    fixture = relationship("Fixture", back_populates="predictions")

    __table_args__ = (
        Index("idx_prediction_fixture", "fixture_id"),
    )