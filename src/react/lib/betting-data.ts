import type {
  DivisionInfo, H2HData, StatsBlock, League, Match,
  MarketSection, OfferLine, RecentMatch, StandingRow,
  MatchResult, HistoryMatch, TeamStat, StatFieldMapping,
  MatchDictRaw, AnalysisResponse, ExpectedMetrics,
  ScheduleResponse, StandingRaw,
} from "./betting/types"
import { DIVISION_MAP, METRIC_MAP, MARKET_ORDER, FALLBACK_MARKETS } from "./betting/constants"
import { formatDateDDMM, formatDateDDMMYYYY } from "./betting/date-utils"
import { evaluateOutcome, flattenMarkets, deriveCategory, deriveLabel } from "./betting/market-parsers"


function getDivisionInfo(div: string): DivisionInfo {
  return DIVISION_MAP[div] ?? { name: div, flag: "🏆", country: div }
}

function emptyH2H(): H2HData {
  return {
    standings: [],
    homeForm: [],
    awayForm: [],
    record: { total: 0, homeWins: 0, awayWins: 0, draws: 0 },
    history: [],
    homeRecentOverall: [],
    homeRecentLocation: [],
    awayRecentOverall: [],
    awayRecentLocation: [],
  }
}

function emptyStats(): StatsBlock {
  return { seasonAverage: [], locationAverage: [], predicted: [] }
}

// Converts a MatchDictRaw to a RecentMatch for a specific team
// Determining if the team was home or away and calculating the result accordingly
function matchDictToRecentForTeam(m: MatchDictRaw, teamName: string): RecentMatch {
  const isHome = m.home_team === teamName
  const scored = isHome ? (m.fthg ?? 0) : (m.ftag ?? 0)
  const conceded = isHome ? (m.ftag ?? 0) : (m.fthg ?? 0)
  const result: MatchResult = scored > conceded ? "W" : scored < conceded ? "L" : "D"
  return {
    date: formatDateDDMM(m.date),
    competition: m.div,
    homeTeam: m.home_team,
    awayTeam: m.away_team,
    homeScore: m.fthg ?? 0,
    awayScore: m.ftag ?? 0,
    result,
  }
}

// Maps a StandingRaw object to a StandingRow object
function mapStandingRow(r: StandingRaw): StandingRow {
  return {
    pos: r.overall_position ?? 99,
    team: r.team,
    played: r.matches_played,
    win: r.wins ?? 0,
    draw: r.draws ?? 0,
    loss: r.losses ?? 0,
    gf: r.goals_scored,
    ga: r.goals_conceded,
    points: r.points,
  }
}

// Maps rolling averages to an array of TeamStat objects for display
const ROLLING_FIELDS: StatFieldMapping = {
  goalsScored: "goals_scored",
  goalsConceded: "goals_conceded",
  shots: "shots",
  shotsTarget: "shots_target",
  corners: "corners",
  fouls: "fouls",
  cards: "cards",
}

// Maps a team averages object to an array of TeamStat objects
const AVERAGE_FIELDS: StatFieldMapping = {
  goalsScored: "avg_goals_scored",
  goalsConceded: "avg_goals_conceded",
  shots: "avg_shots",
  shotsTarget: "avg_shots_target",
  corners: "avg_corners",
  fouls: "avg_fouls",
  cards: "avg_cards",
}

// Map home and away statistics to an array of TeamStat objects for display
function mapStatsToTeamStat(
  homeAvg: object | null | undefined,
  awayAvg: object | null | undefined,
  fields: StatFieldMapping,
): TeamStat[] {
  const r = (v: number | null | undefined) => Math.round((v ?? 0) * 10) / 10
  const h = (field: string) => r((homeAvg as Record<string, number | null | undefined>)?.[field])
  const a = (field: string) => r((awayAvg as Record<string, number | null | undefined>)?.[field])
  return [
    { label: "Goals Scored", home: h(fields.goalsScored), away: a(fields.goalsScored) },
    { label: "Goals Conceded", home: h(fields.goalsConceded), away: a(fields.goalsConceded) },
    { label: "Shots / Game", home: h(fields.shots), away: a(fields.shots) },
    { label: "Shots on Target", home: h(fields.shotsTarget), away: a(fields.shotsTarget) },
    { label: "Corners", home: h(fields.corners), away: a(fields.corners) },
    { label: "Fouls", home: h(fields.fouls), away: a(fields.fouls) },
    { label: "Cards", home: h(fields.cards), away: a(fields.cards) },
  ]
}

// Maps H2H match data to a simplified history format for display
function mapH2HToHistory(h2h: MatchDictRaw[]): HistoryMatch[] {
  return h2h.map((m) => ({
    date: formatDateDDMMYYYY(m.date),
    home: m.home_team,
    away: m.away_team,
    homeScore: m.fthg ?? 0,
    awayScore: m.ftag ?? 0,
  }))
}

// Parses a string representation of a match result into the MatchResult type
function parseMatchResult(s: string): MatchResult {
  if (s === "W" || s === "D" || s === "L") return s
  console.warn(`Unexpected form result: "${s}"`)
  return "D"
}

// Maps schedule data to an array of League objects, each containing matches with basic info
export function mapScheduleToLeagues(
  data: ScheduleResponse,
  offset: number,
): League[] {
  return data.competitions
    .map((comp) => {
      const info = getDivisionInfo(comp.div)
      return {
        id: comp.div,
        name: info.name,
        flag: info.flag,
        country: info.country,
        matches: comp.matches.map((m) => {
          const matchDate = data.date
          const today = new Date().toISOString().slice(0, 10)
          return {
            id: String(m.id),
            dayOffset: offset,
            date: matchDate,
            time: (m.time ?? "").slice(0, 5),
            homeTeam: m.home_team,
            awayTeam: m.away_team,
            homeScore: (m as any).homeScore ?? null,
            awayScore: (m as any).awayScore ?? null,
            isPast: matchDate < today,
            odds: [] as MarketSection[],
            stats: emptyStats(),
            h2h: emptyH2H(),
          } satisfies Match
        }),
      } satisfies League
    })
    .filter((l) => l.matches.length > 0)
}

// Maps analysis data to a Match object, including odds, stats, and H2H data
export function mapAnalysisToMatchStats(data: AnalysisResponse): Partial<Match> {
  const mi = data.match_info
  const h = mi.home_team
  const a = mi.away_team

  // Odds
  const markets: MarketSection[] = []

  // Extract expected metrics from the payload if available
  const rawPayload = mi.payload as Record<string, unknown> | null | undefined
  const expectedMetrics = (rawPayload?.expected_metrics ?? undefined) as ExpectedMetrics | undefined
  if (rawPayload && typeof rawPayload === "object") {
    // Extract markets from the payload
    const marketsNode = rawPayload.markets as Record<string, unknown> | undefined
    // Flatten the markets and group offers by category
    if (marketsNode && typeof marketsNode === "object") {
      const flat = flattenMarkets(marketsNode)
      const grouped: Map<string, OfferLine[]> = new Map()

      for (const [path, value] of Object.entries(flat)) {
        if (path.includes("1x2::poisson")) continue

        // Derive category and label
        const category = deriveCategory(path)
        const label = deriveLabel(path)
        const offer: OfferLine = { label, predicted: value }

        // If the category is "Match Result (1X2)", set the odds based on the match info averages
        if (category === "Match Result (1X2)") {
          if (label === "Home Win" || label === "1") offer.odds = mi.avgh ?? undefined
          else if (label === "Draw" || label === "X") offer.odds = mi.avgd ?? undefined
          else if (label === "Away Win" || label === "2") offer.odds = mi.avga ?? undefined
        }

        // Group offers by category for later processing
        const existing = grouped.get(category)
        if (existing) {
          existing.push(offer)
        } else {
          grouped.set(category, [offer])
        }
      }

      // For each category, determine the best offer and set the predicted label based on expected metrics if available
      for (const [category, offers] of grouped) {
        const catLower = category.toLowerCase();

        // Sort the offers based on specific rules
        const buildSortKey = (label: string): number[] => {
          const lbl = label.toLowerCase().trim();

          if (catLower.includes("highest scoring half")) {
            const order: Record<string, number> = { "1st half": 0, "draw": 1, "2nd half": 2 };
            return [order[lbl] ?? 3];
          }

          if (catLower === "double chance") {
            const order: Record<string, number> = { "home or draw": 0, "draw or away": 1, "home or away": 2 };
            return [order[lbl] ?? 3];
          }

          if (catLower.includes("european handicap")) {
            const m = lbl.match(/(\d+):(\d+) \((home|draw|away)\)/);
            if (m) {
              const homeAdded = parseInt(m[1], 10);
              const awayAdded = parseInt(m[2], 10);
              const net = homeAdded - awayAdded;
              const outcomeOrder: Record<string, number> = { home: 0, draw: 1, away: 2 };
              return [net, outcomeOrder[m[3]]];
            }
          }

          if (catLower.includes("asian handicap")) {
            const m = lbl.match(/(home|away) ([+-]\d+\.\d+)/);
            if (m) {
              const handicap = parseFloat(m[2]);
              const isHome = m[1] === "home";
              const pairedHomeHandicap = isHome ? handicap : -handicap;
              return [pairedHomeHandicap, isHome ? 0 : 1];
            }
          }

          if (catLower.includes("match result & total goals")) {
            const parts = lbl.split("&").map(s => s.trim());
            const result = parts[0];
            const rest = parts[1] || "";
            const lineMatch = rest.match(/\d+\.\d+/);
            const line = lineMatch ? parseFloat(lineMatch[0]) : 0;
            const isUnder = rest.includes("under") ? 0 : 1;
            const rp = ["1", "x", "2"].indexOf(result);
            return [line, rp >= 0 ? rp : 0, isUnder];
          }

          if (catLower.includes("double chance & total goals")) {
            const parts = lbl.split("&").map(s => s.trim());
            const result = parts[0];
            const rest = parts[1] || "";
            const lineMatch = rest.match(/\d+\.\d+/);
            const line = lineMatch ? parseFloat(lineMatch[0]) : 0;
            const isUnder = rest.includes("under") ? 0 : 1;
            const rp = ["1x", "x2", "12"].indexOf(result);
            return [line, rp >= 0 ? rp : 0, isUnder];
          }

          if (catLower.includes("match result & gg")) {
            const parts = lbl.split("&").map(s => s.trim());
            const result = parts[0];
            const ggPart = (parts[1] || "").toLowerCase();
            const isGG = ggPart === "gg" ? 0 : 1;
            const rp = ["1", "x", "2"].indexOf(result);
            return [rp >= 0 ? rp : 0, isGG];
          }

          if (catLower.includes("double chance & gg")) {
            const parts = lbl.split("&").map(s => s.trim());
            const result = parts[0];
            const ggPart = (parts[1] || "").toLowerCase();
            const isGG = ggPart === "gg" ? 0 : 1;
            const rp = ["1x", "x2", "12"].indexOf(result);
            return [rp >= 0 ? rp : 0, isGG];
          }

          if (lbl.startsWith("over ") || lbl.startsWith("under ")) {
            const m = lbl.match(/(\d+\.\d+)/);
            const line = m ? parseFloat(m[0]) : 0;
            const isUnder = lbl.startsWith("under ") ? 0 : 1;
            return [line, isUnder];
          }

          // Base fallback — Home/1/Yes → Draw/X → Away/2/No
          let group = 3;
          if (lbl.includes("home") || lbl === "1" || lbl === "yes") group = 0;
          else if (lbl.includes("draw") || lbl === "x") group = 1;
          else if (lbl.includes("away") || lbl === "2" || lbl === "no") group = 2;
          return [group];
        };

        offers.sort((a, b) => {
          const keyA = buildSortKey(a.label);
          const keyB = buildSortKey(b.label);
          for (let i = 0; i < Math.max(keyA.length, keyB.length); i++) {
            const diff = (keyA[i] ?? 0) - (keyB[i] ?? 0);
            if (diff !== 0) return diff;
          }
          return 0;
        });

        // Determine the best offer based on the predicted value
        const best = offers.reduce((a, b) => ((a.predicted ?? 0) > (b.predicted ?? 0) ? a : b));
        let predictedLabel = best.label;
        
        // Use expected metrics to determine the predicted label for the category
        if (expectedMetrics) {
          const metricFn = METRIC_MAP[category];
          if (metricFn) {
            const metricVal = metricFn(expectedMetrics);
            predictedLabel = metricVal?.toFixed(2) ?? best.label;
          } 
        }
        
        // Push the market section
        markets.push({ title: category, offers, predictedLabel });
      }
    }
  }

  // Result evaluation from actual stats without predicted metrics
  if (data.actual_stats) {
    if (markets.length === 0) {
      markets.push(...FALLBACK_MARKETS);
    }

    // Evaluate the outcome of each offer based on the actual stats
    for (const section of markets) {
      for (const offer of section.offers) {
        offer.resultStatus = evaluateOutcome(offer.label, data.actual_stats, section.title);
      }
    }
  }

  // Stats
  const avgs = data.averages
  const dyn = data.dynamic_averages
  // Map the averages and rolling averages to a StatsBlock for display
  const stats: StatsBlock = {
    seasonAverage: mapStatsToTeamStat(avgs.home, avgs.away, AVERAGE_FIELDS),
    locationAverage: mapStatsToTeamStat(dyn.home_team_last_5_home, dyn.away_team_last_5_away, ROLLING_FIELDS),
    predicted: mapStatsToTeamStat(dyn.home_team_last_5_overall, dyn.away_team_last_5_overall, ROLLING_FIELDS).filter(stat => stat.label !== "Goals Conceded"),
  }

  // H2H
  const standings = data.standings
  // Map the H2H data to an H2HData object for display
  const h2hData: H2HData = {
    standings: (standings.overall ?? []).map(mapStandingRow),
    homeForm: (data.form.home_team ?? []).map(parseMatchResult),
    awayForm: (data.form.away_team ?? []).map(parseMatchResult),
    record: {
      total: data.h2h_stats.total,
      homeWins: data.h2h_stats.home_wins,
      awayWins: data.h2h_stats.away_wins,
      draws: data.h2h_stats.draws,
    },
    history: mapH2HToHistory(data.h2h ?? []),
    homeRecentOverall: (data.recent_form.home_team ?? []).map((m) =>
      matchDictToRecentForTeam(m, h),
    ),
    homeRecentLocation: (data.contextual_form.home_team_home ?? []).map((m) =>
      matchDictToRecentForTeam(m, h),
    ),
    awayRecentOverall: (data.recent_form.away_team ?? []).map((m) =>
      matchDictToRecentForTeam(m, a),
    ),
    awayRecentLocation: (data.contextual_form.away_team_away ?? []).map((m) =>
      matchDictToRecentForTeam(m, a),
    ),
  }

  // If actual stats are available, map them to the actual field in the StatsBlock
  if (data.actual_stats) {
    const as = data.actual_stats
    stats.actual = [
      { label: "Goals Scored", home: as.fthg ?? 0, away: as.ftag ?? 0 },
      { label: "Shots", home: as.home_shots ?? 0, away: as.away_shots ?? 0 },
      { label: "Shots on Target", home: as.hst ?? 0, away: as.ast ?? 0 },
      { label: "Corners", home: as.hc ?? 0, away: as.ac ?? 0 },
      { label: "Fouls", home: as.hf ?? 0, away: as.af ?? 0 },
      { label: "Cards", home: (as.hy ?? 0) + (as.hr ?? 0), away: (as.ay ?? 0) + (as.ar ?? 0) },
    ]
  }

// Sort the markets based on a predefined order
  markets.sort((a, b) => {
    const indexA = MARKET_ORDER.indexOf(a.title);
    const indexB = MARKET_ORDER.indexOf(b.title);

    // If both 'a' and 'b' are in the list, sort them based on their index
    if (indexA !== -1 && indexB !== -1) return indexA - indexB;
    
    // If 'a' is in the list, but 'b' is not, 'a' will be moved up
    if (indexA !== -1) return -1;
    
    // If 'b' is in the list, but 'a' is not, 'b' will be moved up
    if (indexB !== -1) return 1;
    
    // If neither is in the list, sort them alphabetically at the end
    return a.title.localeCompare(b.title);
  });

  return { odds: markets, stats, h2h: h2hData }
}
