import type { DivisionInfo, ExpectedMetrics } from "./types"

// Division mapping for multiple football leagues with their respective names, flags, and countries.
export const DIVISION_MAP: Record<string, DivisionInfo> = {
  E0: { name: "Premier League", flag: "gb-eng", country: "England" },
  SP1: { name: "La Liga", flag: "es", country: "Spain" },
  I1: { name: "Serie A", flag: "it", country: "Italy" },
  D1: { name: "Bundesliga", flag: "de", country: "Germany" },
  F1: { name: "Ligue 1", flag: "fr", country: "France" },
  E1: { name: "Championship", flag: "gb-eng", country: "England" },
  SP2: { name: "La Liga 2", flag: "es", country: "Spain" },
  I2: { name: "Serie B", flag: "it", country: "Italy" },
  D2: { name: "2. Bundesliga", flag: "de", country: "Germany" },
  F2: { name: "Ligue 2", flag: "fr", country: "France" },
  N1: { name: "Eredivisie", flag: "nl", country: "Netherlands" },
  P1: { name: "Primeira Liga", flag: "pt", country: "Portugal" },
  B1: { name: "Pro League", flag: "be", country: "Belgium" },
  T1: { name: "Super Lig", flag: "tr", country: "Turkey" },
  G1: { name: "Super League", flag: "gr", country: "Greece" },
}

// Mapping of expected metrics to their corresponding values
export const METRIC_MAP: Record<string, (em: ExpectedMetrics) => number | undefined> = {
  "Total Goals": (em) => em.match.total_goals,
  "Home Goals": (em) => em.home.goals,
  "Away Goals": (em) => em.away.goals,
  "Total Shots": (em) => em.match.total_shots,
  "Home Shots": (em) => em.home.shots,
  "Away Shots": (em) => em.away.shots,
  "Total Shots On Target": (em) => em.match.total_shots_target,
  "Home Shots On Target": (em) => em.home.shots_target,
  "Away Shots On Target": (em) => em.away.shots_target,
  "Total Corners": (em) => em.match.total_corners,
  "Home Corners": (em) => em.home.corners,
  "Away Corners": (em) => em.away.corners,
  "Total Fouls": (em) => em.match.total_fouls,
  "Home Fouls": (em) => em.home.fouls,
  "Away Fouls": (em) => em.away.fouls,
  "Total Cards": (em) => em.match.total_cards,
  "Home Cards": (em) => em.home.cards,
  "Away Cards": (em) => em.away.cards,
  "Home Goals (1st Half)": (em) => em.home["1h_goals"],
  "Away Goals (1st Half)": (em) => em.away["1h_goals"],
  "Home Goals (2nd Half)": (em) => em.home["2h_goals"],
  "Away Goals (2nd Half)": (em) => em.away["2h_goals"],
  "Total Goals (1st Half)": (em) => em.match["1h_goals"],
  "Total Goals (2nd Half)": (em) => em.match["2h_goals"],
}

// Display order for betting markets
export const MARKET_ORDER = [
  "Match Result (1X2)",
  "Double Chance",
  "Draw No Bet",
  "Both Teams To Score",
  "Both Teams To Score & Over 2.5",
  "Both Teams To Score & Over 3.5",
  "Both Teams To Score or Over 2.5",
  "Both Teams To Score or Over 3.5",

  "Total Goals",
  "Total Goals (Interval)",
  "Home Goals",
  "Away Goals",
  "Home Goals (Interval)",
  "Away Goals (Interval)",

  "Match Result & GG",
  "Match Result & Total Goals",
  "Double Chance & GG",
  "Double Chance & Total Goals",
  "Matrix Combinations",

  "Half Time or Full Time",
  "Highest Scoring Half",
  "Goal In Both Halves",
  "To Win Both Halves",
  "To Win At Least One Half",
  "Total Goals (1st Half)",
  "Total Goals (2nd Half)",
  "Home Goals (1st Half)",
  "Away Goals (1st Half)",
  "Home Goals (2nd Half)",
  "Away Goals (2nd Half)",

  "Clean Sheet",
  "Win To Nil",
  "Asian Handicap",
  "European Handicap",

  "Corners (1X2)",
  "Total Corners",
  "Home Corners",
  "Away Corners",

  "Cards (1X2)",
  "Total Cards",
  "Home Cards",
  "Away Cards",

  "Shots (1X2)",
  "Total Shots",
  "Home Shots",
  "Away Shots",
  "Shots On Target (1X2)",
  "Total Shots On Target",
  "Home Shots On Target",
  "Away Shots On Target",

  "Fouls (1X2)",
  "Total Fouls",
  "Home Fouls",
  "Away Fouls"
];

type Offer = { label: string };

// Helper function to create Over/Under offers for a given range
const generateUnderOver = (min: number, max: number) => {
  const offers = [];
    for (let i = min; i <= max; i++) {
      offers.push({ label: `Over ${i}.5` }, { label: `Under ${i}.5` });
    }
  return offers;
};

// Helper function to create Asian Handicap offers for a given range
export const generateAsianHandicap = (maxHome: number, maxAway: number): Offer[] => {
  const offers: Offer[] = [];
  
  for (let i = maxHome; i >= 1; i--) {
    const line = i - 0.5;
    offers.push({ label: `Home -${line}` }, { label: `Away +${line}` });
  }
  
  for (let i = 1; i <= maxAway; i++) {
    const line = i - 0.5;
    offers.push({ label: `Home +${line}` }, { label: `Away -${line}` });
  }

  return offers;
};

// Helper function to create European Handicap offers for a given range
export const generateEuropeanHandicap = (maxHome: number, maxAway: number): Offer[] => {
  const offers: Offer[] = [];
  const outcomes = ["Home", "Draw", "Away"];

  for (let i = 1; i <= maxHome; i++) {
    outcomes.forEach(outcome => offers.push({ label: `${i}:0 (${outcome})` }));
  }

  for (let i = 1; i <= maxAway; i++) {
    outcomes.forEach(outcome => offers.push({ label: `0:${i} (${outcome})` }));
  }

  return offers;
};

// Helper function to create interval offers for total goals, home goals, and away goals
export const generateGoalIntervals = (maxStart: number, maxEnd: number): Offer[] => {
  const offers: Offer[] = [];
  
  for (let start = 1; start <= maxStart; start++) {
    for (let end = start + 1; end <= maxEnd; end++) {
      offers.push({ label: `${start} - ${end}` });
    }
  }

  return offers ;
};

// Helper function to create Double Chance & Total Goals offers for a given range
export const generateDCAndGoals = (minIdx: number, maxIdx: number): Offer[] => {
  const offers: Offer[] = [];
  const outcomes = ["1X", "X2", "12"];

  for (let i = minIdx; i <= maxIdx; i++) {
    const line = i - 0.5;
    outcomes.forEach(o => offers.push({ label: `${o} & Under ${line}` }));
    outcomes.forEach(o => offers.push({ label: `${o} & Over ${line}` }));
  }

  return offers;
};

// Helper function to create Match Result & Total Goals offers for a given range
export const generateMRAndGoals = (minIdx: number, maxIdx: number): Offer[] => {
  const offers: Offer[] = [];
  const outcomes = ["1", "X", "2"];

  for (let i = minIdx; i <= maxIdx; i++) {
    const line = i - 0.5;
    outcomes.forEach(o => offers.push({ label: `${o} & Under ${line}` }));
    outcomes.forEach(o => offers.push({ label: `${o} & Over ${line}` }));
  }

  return offers;
};

// Fallback markets to be used when prediction data is unavailable
export const FALLBACK_MARKETS = [
  { title: "Match Result (1X2)", offers: [{ label: "1" }, { label: "X" }, { label: "2" }] },
  { title: "Double Chance", offers: [{ label: "1X" }, { label: "12" }, { label: "X2" }] },
  { title: "Draw No Bet", offers: [{ label: "Home" }, { label: "Away" }] },
  { title: "Half Time or Full Time", offers: [{ label: "1" }, { label: "X" }, { label: "2" }] },
  { title: "Both Teams To Score", offers: [{ label: "Yes" }, { label: "No" }] },
  { title: "Both Teams To Score & Over 2.5", offers: [{ label: "Yes" }, { label: "No" }] },
  { title: "Both Teams To Score & Over 3.5", offers: [{ label: "Yes" }, { label: "No" }] },
  { title: "Both or Over 2.5", offers: [{ label: "Yes" }, { label: "No" }] },
  { title: "BTTS or Over 3.5", offers: [{ label: "Yes" }, { label: "No" }] },
        
  { title: "Match Result & GG", offers: [{ label: "1 & GG" }, { label: "X & GG" }, { label: "2 & GG" }, { label: "1 & NG" }, { label: "X & NG" }, { label: "2 & NG" }] },
  { title: "Match Result & Total Goals", offers: generateMRAndGoals(1, 5) },
  { title: "Double Chance & GG", offers: [{ label: "1X & GG" }, { label: "12 & GG" }, { label: "X2 & GG" }, { label: "1X & NG" }, { label: "12 & NG" }, { label: "X2 & NG" }] },
  { title: "Double Chance & Total Goals", offers: generateDCAndGoals(1, 5) },

  { title: "Total Goals", offers: generateUnderOver(0, 7) },
  { title: "Home Goals", offers: generateUnderOver(0, 3) },
  { title: "Away Goals", offers: generateUnderOver(0, 3) },
  { title: "Total Goals (Interval)", offers: generateGoalIntervals(1, 6)},
  { title: "Home Goals (Interval)", offers: generateGoalIntervals(1, 4)},
  { title: "Away Goals (Interval)", offers: generateGoalIntervals(1, 4)},

  { title: "Total Goals (1st Half)", offers: generateUnderOver(0, 4) },
  { title: "Total Goals (2nd Half)", offers: generateUnderOver(0, 4) },
  { title: "Home Goals (1st Half)", offers: generateUnderOver(0, 2) },
  { title: "Away Goals (1st Half)", offers: generateUnderOver(0, 2) },
  { title: "Home Goals (2nd Half)", offers: generateUnderOver(0, 2) },
  { title: "Away Goals (2nd Half)", offers: generateUnderOver(0, 2) },
        
  { title: "Highest Scoring Half", offers: [{ label: "1st Half" }, { label: "Draw" }, { label: "2nd Half" }] },
  { title: "Goal In Both Halves", offers: [{ label: "Yes" }, { label: "No" }] },
  { title: "To Win Both Halves", offers: [{ label: "Home" }, { label: "Away" }] },
  { title: "To Win At Least One Half", offers: [{ label: "Home" }, { label: "Away" }] },

  { title: "Clean Sheet", offers: [{ label: "Home" }, { label: "Away" }] },
  { title: "Win To Nil", offers: [{ label: "Home" }, { label: "Away" }] },
  { title: "Asian Handicap", offers: generateAsianHandicap(3, 3) },
  { title: "European Handicap", offers: generateEuropeanHandicap(3, 3) },

  { title: "Total Corners", offers: generateUnderOver(3, 14) },
  { title: "Home Corners", offers: generateUnderOver(0, 10) },
  { title: "Away Corners", offers: generateUnderOver(0, 10) },
  { title: "Corners (1X2)", offers: [{ label: "1" }, { label: "X" }, { label: "2" }] },

  { title: "Total Cards", offers: generateUnderOver(0, 6) },
  { title: "Home Cards", offers: generateUnderOver(0, 4) },
  { title: "Away Cards", offers: generateUnderOver(0, 4) },
  { title: "Cards (1X2)", offers: [{ label: "1" }, { label: "X" }, { label: "2" }] },

  { title: "Total Shots", offers: generateUnderOver(13, 31) },
  { title: "Home Shots", offers: generateUnderOver(3, 16) },
  { title: "Away Shots", offers: generateUnderOver(3, 16) },
  { title: "Shots (1X2)", offers: [{ label: "1" }, { label: "X" }, { label: "2" }] },

  { title: "Total Shots On Target", offers: generateUnderOver(3, 19) },
  { title: "Home Shots On Target", offers: generateUnderOver(0, 12) },
  { title: "Away Shots On Target", offers: generateUnderOver(0, 12) },
  { title: "Shots On Target (1X2)", offers: [{ label: "1" }, { label: "X" }, { label: "2" }] },

  { title: "Total Fouls", offers: generateUnderOver(14, 29) },
  { title: "Home Fouls", offers: generateUnderOver(3, 16) },
  { title: "Away Fouls", offers: generateUnderOver(3, 16) },
  { title: "Fouls (1X2)", offers: [{ label: "1" }, { label: "X" }, { label: "2" }] }
];