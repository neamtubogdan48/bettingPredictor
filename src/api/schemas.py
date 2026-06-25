from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict


# Fields returned by _match_to_dict() in api_utils.py
class MatchDict(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    div: str
    season: str
    date: Optional[str] = None
    time: Optional[str] = None
    home_team: str
    away_team: str
    fthg: Optional[int] = None
    ftag: Optional[int] = None
    hthg: Optional[int] = None
    htag: Optional[int] = None
    ftr: Optional[str] = None
    htr: Optional[str] = None
    home_shots: Optional[int] = None
    away_shots: Optional[int] = None
    hst: Optional[int] = None
    ast: Optional[int] = None
    hc: Optional[int] = None
    ac: Optional[int] = None
    hf: Optional[int] = None
    af: Optional[int] = None
    hy: Optional[int] = None
    ay: Optional[int] = None
    hr: Optional[int] = None
    ar: Optional[int] = None


# Fields returned for H2H match summaries
class H2HMatchSummary(BaseModel):
    data: Optional[str] = None
    home_team: str
    away_team: str
    home_goals: Optional[int] = None
    away_goals: Optional[int] = None
    final_result: Optional[str] = None


# Fields returned for match info
class MatchInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    date: Optional[str] = None
    time: Optional[str] = None
    home_team: str
    away_team: str
    div: str
    season: str
    avgh: Optional[float] = None
    avgd: Optional[float] = None
    avga: Optional[float] = None
    # payload is a raw JSONB column whose internal shape varies across predictions
    payload: Optional[Dict[str, Any]] = None


# Per-team rolling-average stats
class TeamAverage(BaseModel):
    team: str
    avg_goals_scored: Optional[float] = None
    avg_goals_conceded: Optional[float] = None
    avg_shots: Optional[float] = None
    avg_shots_target: Optional[float] = None
    avg_corners: Optional[float] = None
    avg_fouls: Optional[float] = None
    avg_cards: Optional[float] = None


# Container for optional home/away team averages
class Averages(BaseModel):
    home: Optional[TeamAverage] = None
    away: Optional[TeamAverage] = None


# Plain dict representation of a match row, used for standings and h2h lists
MvRowDict = Dict[str, Any]


# Standings for a league, including home/away breakdowns
class Standings(BaseModel):
    overall: List[MvRowDict]
    home: List[MvRowDict]
    away: List[MvRowDict]


# Recent matches for each team
class RecentForm(BaseModel):
    home_team: List[MatchDict]
    away_team: List[MatchDict]


# Location-specific recent matches (home-team-at-home, away-team-away)
class ContextualForm(BaseModel):
    home_team_home: List[MatchDict]
    away_team_away: List[MatchDict]


# Stats averaged over the last N matches
class RollingAverage(BaseModel):
    matches_used: int
    goals_scored: Optional[float] = None
    goals_conceded: Optional[float] = None
    shots: Optional[float] = None
    shots_target: Optional[float] = None
    corners: Optional[float] = None
    fouls: Optional[float] = None
    cards: Optional[float] = None


# Rolling averages for each team/location combination
class DynamicAverages(BaseModel):
    home_team_last_5_overall: RollingAverage
    away_team_last_5_overall: RollingAverage
    home_team_last_5_home: RollingAverage
    away_team_last_5_away: RollingAverage


# Recent form strings: 'W', 'D', 'L'
class Form(BaseModel):
    home_team: List[str]
    away_team: List[str]


# Aggregate head-to-head statistics
class H2HStats(BaseModel):
    total: int
    home_wins: int
    away_wins: int
    draws: int


# Last matches for each team, used for detailed display
class H2HLastMatches(BaseModel):
    home_team_detailed: List[H2HMatchSummary]
    away_team_detailed: List[H2HMatchSummary]


# Full response payload for /fixtures/{fixture_id}/analysis
class MatchAnalysisResponse(BaseModel):
    match_info: MatchInfo
    standings: Standings
    averages: Averages
    recent_form: RecentForm
    contextual_form: ContextualForm
    h2h: List[MatchDict]
    dynamic_averages: DynamicAverages
    actual_stats: Optional[MatchDict] = None
    form: Form
    h2h_stats: H2HStats
    h2h_last_matches: H2HLastMatches
