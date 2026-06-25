export type MatchResult = "W" | "D" | "L"

// Represents a single betting offer line
export interface OfferLine {
  label: string
  predicted?: number
  odds?: number
  resultStatus?: "won" | "lost" | "void"
}

// Represents a section of betting markets
export interface MarketSection {
  title: string
  offers: OfferLine[]
  predictedLabel?: string
}

// Represents a betting market associated offers
export interface ExpectedMetrics {
  match: {
    total_goals: number
    total_corners: number
    total_cards: number
    total_shots: number
    total_shots_target: number
    total_fouls: number
    "1h_goals": number
    "2h_goals": number
  }
  home: {
    goals: number
    corners: number
    cards: number
    shots: number
    shots_target: number
    fouls: number
    "1h_goals": number
    "2h_goals": number
  }
  away: {
    goals: number
    corners: number
    cards: number
    shots: number
    shots_target: number
    fouls: number
    "1h_goals": number
    "2h_goals": number
  }
}

// Represents team statistics for a match
export interface TeamStat {
  label: string
  home: number
  away: number
  unit?: string
}

// Represents a block of statistics for a match, including averages and actual stats
export interface StatsBlock {
  seasonAverage: TeamStat[]
  locationAverage: TeamStat[]
  predicted: TeamStat[]
  actual?: TeamStat[]
}

// Represents a single row in the standings table
export interface StandingRow {
  pos: number
  team: string
  played: number
  win: number
  draw: number
  loss: number
  gf: number
  ga: number
  points: number
}

// Represents a single match in the head-to-head data
export interface HistoryMatch {
  date: string
  home: string
  away: string
  homeScore: number
  awayScore: number
}

// Represents a single match in the recent matches data
export interface RecentMatch {
  date: string
  competition: string
  homeTeam: string
  awayTeam: string
  homeScore: number
  awayScore: number
  result: MatchResult
}

// Represents the head-to-head data for a match, including standings, recent form, and history
export interface H2HData {
  standings: StandingRow[]
  homeForm: MatchResult[]
  awayForm: MatchResult[]
  record: { total: number; homeWins: number; awayWins: number; draws: number }
  history: HistoryMatch[]
  homeRecentOverall: RecentMatch[]
  homeRecentLocation: RecentMatch[]
  awayRecentOverall: RecentMatch[]
  awayRecentLocation: RecentMatch[]
}

// Represents a single match with complete data
export interface Match {
  id: string
  dayOffset: number
  date: string
  time: string
  homeTeam: string
  awayTeam: string
  homeScore?: number | null
  awayScore?: number | null
  isPast: boolean
  odds: MarketSection[]
  stats: StatsBlock
  h2h: H2HData
}

// Represents a league with its associated matches
export interface League {
  id: string
  name: string
  flag: string
  country: string
  matches: Match[]
}

// Represents a mapping of league IDs to their name, flag, and country information
export interface DivisionInfo {
  name: string
  flag: string
  country: string
}

// Represents a mapping of average statistics for a team
export interface StatFieldMapping {
  goalsScored: string
  goalsConceded: string
  shots: string
  shotsTarget: string
  corners: string
  fouls: string
  cards: string
}


// Represents a single match in the schedule response from the backend
export interface ScheduleMatchRaw {
  id: number
  time: string | null
  home_team: string
  away_team: string
}

// Represents matches from a specific competition in the schedule response from the backend
export interface ScheduleCompRaw {
  div: string
  matches: ScheduleMatchRaw[]
}

// Represents the competitions in the schedule response from the backend
export interface ScheduleResponse {
  date: string
  competitions: ScheduleCompRaw[]
}

// Represents average statistics for a team in the analysis response from the backend
export interface RollingAvg {
  matches_used: number
  goals_scored: number | null
  goals_conceded: number | null
  shots: number | null
  shots_target: number | null
  corners: number | null
  fouls: number | null
  cards: number | null
}

// Represents team averages for a specific team in the analysis response from the backend
export interface TeamAverages {
  team: string
  avg_goals_scored: number | null
  avg_goals_conceded: number | null
  avg_shots: number | null
  avg_shots_target: number | null
  avg_corners: number | null
  avg_fouls: number | null
  avg_cards: number | null
}

// Represents a single match statistics entry in the analysis response from the backend
export interface MatchDictRaw {
  id: number
  div: string
  season: string
  date: string | null
  time: string | null
  home_team: string
  away_team: string
  fthg: number | null
  ftag: number | null
  hthg: number | null
  htag: number | null
  ftr: string | null
  htr: string | null
  home_shots: number | null
  away_shots: number | null
  hst: number | null
  ast: number | null
  hc: number | null
  ac: number | null
  hf: number | null
  af: number | null
  hy: number | null
  ay: number | null
  hr: number | null
  ar: number | null
}

// Represents the standings statistics for both teams in the analysis response from the backend
export interface StandingRaw {
  overall_position: number | null
  team: string
  matches_played: number
  wins: number
  draws: number
  losses: number
  goals_scored: number
  goals_conceded: number
  points: number
  home_position: number | null
  home_matches_played: number
  home_goals_scored: number
  home_goals_conceded: number
  home_points: number
  away_position: number | null
  away_matches_played: number
  away_goals_scored: number
  away_goals_conceded: number
  away_points: number
}

// Represents the head-to-head match data in the analysis response from the backend
export interface H2HMatchRaw {
  data: string
  home_team: string
  away_team: string
  home_goals: number
  away_goals: number
  final_result: string
}

// Represents the complete analysis response from the backend
export interface AnalysisResponse {
  match_info: {
    date: string | null
    time: string | null
    home_team: string
    away_team: string
    div: string
    season: string
    avgh: number | null
    avgd: number | null
    avga: number | null
    payload: unknown
  }
  standings: {
    overall: StandingRaw[]
    home: StandingRaw[]
    away: StandingRaw[]
  }
  averages: {
    home: TeamAverages | null
    away: TeamAverages | null
  }
  recent_form: {
    home_team: MatchDictRaw[]
    away_team: MatchDictRaw[]
  }
  contextual_form: {
    home_team_home: MatchDictRaw[]
    away_team_away: MatchDictRaw[]
  }
  h2h: MatchDictRaw[]
  dynamic_averages: {
    home_team_last_5_overall: RollingAvg
    away_team_last_5_overall: RollingAvg
    home_team_last_5_home: RollingAvg
    away_team_last_5_away: RollingAvg
  }
  actual_stats: MatchDictRaw | null
  form: {
    home_team: string[]
    away_team: string[]
  }
  h2h_stats: {
    total: number
    home_wins: number
    away_wins: number
    draws: number
  }
  h2h_last_matches: {
    home_team_detailed: H2HMatchRaw[]
    away_team_detailed: H2HMatchRaw[]
  }
}
