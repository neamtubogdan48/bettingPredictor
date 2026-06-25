from sqlalchemy import Column, Integer, String, Date, Time, Float, ForeignKey, Index, UniqueConstraint, CheckConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base, relationship


Base = declarative_base()


# Models for the database tables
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

    home_shots = Column("home_shots", Integer, nullable=True)
    away_shots = Column("away_shots", Integer, nullable=True)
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
        Index("idx_match_home_team_date", "home_team", "date"),
        Index("idx_match_away_team_date", "away_team", "date"),
        Index("idx_match_h2h_home", "home_team", "away_team", "date"),
        Index("idx_match_h2h_away", "away_team", "home_team", "date"),
        Index("idx_match_div_season_date", "div", "season", "date"),
        UniqueConstraint("home_team", "away_team", "season", "date"),
        CheckConstraint("ftr IN ('H', 'D', 'A')"),
        CheckConstraint("fthg >= 0"),
        CheckConstraint("ftag >= 0"),
    )


class StandingsHistory(Base):
    __tablename__ = "standings_history"

    id = Column(Integer, primary_key=True)

    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False)

    season = Column(String, nullable=False)
    date = Column(Date, nullable=False)
    team_name = Column(String, nullable=False)

    points_before_match = Column(Integer, nullable=True, default=0)
    wins_before_match = Column(Integer, default=0)
    draws_before_match = Column(Integer, default=0)
    losses_before_match = Column(Integer, default=0)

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