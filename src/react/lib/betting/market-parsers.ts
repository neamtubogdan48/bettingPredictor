// Evaluates the outcome of a bet, comparing predicted vs actual results
export function evaluateOutcome(
  label: string,
  stats: any,
  category?: string
): "won" | "lost" | "void" | undefined {
  if (!stats || stats.fthg == null || stats.ftag == null) return undefined;

  const lbl = label.toLowerCase().replace(/\s+/g, " ").trim();
  const cat = (category || "").toLowerCase().replace(/\s+/g, " ").trim();

  const fthg = Number(stats.fthg);
  const ftag = Number(stats.ftag);
  const totalGoals = fthg + ftag;

  // Calculating half-time and second-half goals
  const hthg = stats.hthg != null ? Number(stats.hthg) : undefined;
  const htag = stats.htag != null ? Number(stats.htag) : undefined;
  const shhg = hthg !== undefined ? fthg - hthg : undefined;
  const shag = htag !== undefined ? ftag - htag : undefined;
  const h1Goals = hthg !== undefined && htag !== undefined ? hthg + htag : undefined;
  const h2Goals = shhg !== undefined && shag !== undefined ? shhg + shag : undefined;

  // 1. Goals intervals
  if (cat.includes("interval")) {
    let target = totalGoals;
    if (cat.includes("home")) target = fthg;
    if (cat.includes("away")) target = ftag;

    if (lbl.includes("1 - 2") || lbl.includes("1-2") || lbl.includes("1 to 2")) return target <= 1 ? "won" : "lost";
    if (lbl.includes("1 - 3") || lbl.includes("1-3") || lbl.includes("1 to 3")) return target >= 1 && target <= 3 ? "won" : "lost";
    if (lbl.includes("1 - 4") || lbl.includes("1-4") || lbl.includes("1 to 4")) return target >= 1 && target <= 4 ? "won" : "lost";
    if (lbl.includes("1 - 5") || lbl.includes("1-5") || lbl.includes("1 to 5")) return target >= 1 && target <= 5 ? "won" : "lost";
    if (lbl.includes("1 - 6") || lbl.includes("1-6") || lbl.includes("1 to 6")) return target >= 1 && target <= 6 ? "won" : "lost";
    if (lbl.includes("2 - 3") || lbl.includes("2-3") || lbl.includes("2 to 3")) return target >= 2 && target <= 3 ? "won" : "lost";
    if (lbl.includes("2 - 4") || lbl.includes("2-4") || lbl.includes("2 to 4")) return target >= 2 && target <= 4 ? "won" : "lost";
    if (lbl.includes("2 - 5") || lbl.includes("2-5") || lbl.includes("2 to 5")) return target >= 2 && target <= 5 ? "won" : "lost";
    if (lbl.includes("2 - 6") || lbl.includes("2-6") || lbl.includes("2 to 6")) return target >= 2 && target <= 6 ? "won" : "lost";
    if (lbl.includes("3 - 4") || lbl.includes("3-4") || lbl.includes("3 to 4")) return target >= 3 && target <= 4 ? "won" : "lost";
    if (lbl.includes("3 - 5") || lbl.includes("3-5") || lbl.includes("3 to 5")) return target >= 3 && target <= 5 ? "won" : "lost";
    if (lbl.includes("3 - 6") || lbl.includes("3-6") || lbl.includes("3 to 6")) return target >= 3 && target <= 6 ? "won" : "lost";
    if (lbl.includes("4 - 5") || lbl.includes("4-5") || lbl.includes("4 to 5")) return target >= 4 && target <= 5 ? "won" : "lost";
    if (lbl.includes("4 - 6") || lbl.includes("4-6") || lbl.includes("4 to 6")) return target >= 4 && target <= 6 ? "won" : "lost";
    if (lbl.includes("5 - 6") || lbl.includes("5-6") || lbl.includes("5 to 6")) return target >= 5 && target <= 6 ? "won" : "lost";

  }

  if (cat.includes("both teams to score")) {
    const isYes = lbl.includes("yes") || lbl === "gg";
    const isNo = lbl.includes("no") || lbl === "ng";
    const bttsMet = fthg > 0 && ftag > 0;

    let conditionMet = bttsMet; 

    const isAndCombo = cat.includes("& over");
    const isOrCombo = cat.includes("or over");

    if (isAndCombo || isOrCombo) {
      const overLine = cat.includes("3.5") || lbl.includes("3.5") ? 3.5 : 2.5;
      const overMet = totalGoals > overLine;
      if (isAndCombo) {
        conditionMet = bttsMet && overMet;
      } else if (isOrCombo) {
        conditionMet = bttsMet || overMet;
      }
    }

    if (isYes) return conditionMet ? "won" : "lost";
    if (isNo) return !conditionMet ? "won" : "lost";
  }

  // 3. Win to Nil & Clean Sheet
  if (cat === "clean sheet") {
    if (lbl === "home") return ftag === 0 ? "won" : "lost";
    if (lbl === "away") return fthg === 0 ? "won" : "lost";
  }
  if (cat === "win to nil") {
    if (lbl === "home" || lbl === "1") return (fthg > ftag && ftag === 0) ? "won" : "lost";
    if (lbl === "away" || lbl === "2") return (ftag > fthg && fthg === 0) ? "won" : "lost";
  }

  // 4. Draw No Bet (DNB)
  if (cat === "draw no bet" || cat === "dnb") {
    if (fthg === ftag) return "void"; 
    if (lbl.includes("home") || lbl === "1" || lbl === "home win") return fthg > ftag ? "won" : "lost";
    if (lbl.includes("away") || lbl === "2" || lbl === "away win") return fthg < ftag ? "won" : "lost";
  }

  // 5. Half Time or Full Time (HT/FT)
  if (cat === "half time or full time" || cat === "ht or ft" || cat.includes("half time or full time")) {
    if (hthg === undefined || htag === undefined) return undefined;
    if (lbl.includes("home") || lbl === "1") return (hthg! > htag! || fthg > ftag) ? "won" : "lost";
    if (lbl.includes("draw") || lbl === "x") return (hthg! === htag! || fthg === ftag) ? "won" : "lost";
    if (lbl.includes("away") || lbl === "2") return (htag! > hthg! || ftag > fthg) ? "won" : "lost";
  }

  // 6. Asian Handicap
  if (cat.includes("asian handicap")) {
    const ahMatch = lbl.match(/(home|away) ([+-]\d+\.\d+)/);
    if (ahMatch) {
      const team = ahMatch[1];
      const handicap = parseFloat(ahMatch[2]);
      if (team === "home") return (fthg + handicap) > ftag ? "won" : "lost";
      if (team === "away") return (ftag + handicap) > fthg ? "won" : "lost";
    }
  }

  // 7. European Handicap
  if (cat.includes("european handicap")) {
    const ehMatch = lbl.match(/^(\d+):(\d+) \((home|draw|away)\)$/);
    if (ehMatch) {
      const adjHg = fthg + parseInt(ehMatch[1]);
      const adjAg = ftag + parseInt(ehMatch[2]);
      const selection = ehMatch[3];
      if (selection === "home") return adjHg > adjAg ? "won" : "lost";
      if (selection === "draw") return adjHg === adjAg ? "won" : "lost";
      if (selection === "away") return adjHg < adjAg ? "won" : "lost";
    }
  }

  // 8. Goal in Both Halves
  if (cat.includes("goal in both halves") || lbl.includes("goal in both halves")) {
    if (h1Goals === undefined || h2Goals === undefined) return undefined;
    const achieved = h1Goals! > 0 && h2Goals! > 0;
    if (lbl.includes("no") || lbl === "ng") return achieved ? "lost" : "won";
    return achieved ? "won" : "lost"; 
  }

  // 9. Highest Scoring Half
  if (cat.includes("highest scoring half")) {
    if (h1Goals === undefined || h2Goals === undefined) return undefined;
    if (lbl.includes("1st") || lbl.includes("first")) return h1Goals! > h2Goals! ? "won" : "lost";
    if (lbl.includes("2nd") || lbl.includes("second")) return h2Goals! > h1Goals! ? "won" : "lost";
    if (lbl.includes("draw") || lbl.includes("equal")) return h1Goals! === h2Goals! ? "won" : "lost";
  }

  // 10. To win both halves
  if (cat.includes("win both halves") && !cat.includes("least")) {
    if (hthg === undefined || htag === undefined || shhg === undefined || shag === undefined) return undefined;
    if (lbl.includes("home")) return (hthg! > htag! && shhg! > shag!) ? "won" : "lost";
    if (lbl.includes("away")) return (htag! > hthg! && shag! > shhg!) ? "won" : "lost";
  }

  // 11. To win at least one half
  if (cat.includes("win at least one half") || cat.includes("wins at least one half")) {
    if (hthg === undefined || htag === undefined || shhg === undefined || shag === undefined) return undefined;
    if (lbl.includes("home")) return (hthg! > htag! || shhg! > shag!) ? "won" : "lost";
    if (lbl.includes("away")) return (htag! > hthg! || shag! > shhg!) ? "won" : "lost";
  }

  // 12. Over/Under bets
  if (lbl.startsWith("over ") || lbl.startsWith("under ")) {
    const isOver = lbl.startsWith("over ");
    const matchLine = lbl.match(/\d+\.\d+/);
    
    if (matchLine) {
      const line = parseFloat(matchLine[0]);
      let evalValue: number | undefined = totalGoals;

      if (cat.includes("corner")) {
        evalValue = cat.includes("home") ? Number(stats.hc ?? 0) : cat.includes("away") ? Number(stats.ac ?? 0) : Number(stats.hc ?? 0) + Number(stats.ac ?? 0);
      } else if (cat.includes("card")) {
        evalValue = cat.includes("home") ? Number(stats.hy ?? 0) + Number(stats.hr ?? 0) : cat.includes("away") ? Number(stats.ay ?? 0) + Number(stats.ar ?? 0) : Number(stats.hy ?? 0) + Number(stats.hr ?? 0) + Number(stats.ay ?? 0) + Number(stats.ar ?? 0);
      } else if (cat.includes("shots target") || cat.includes("shots on target")) {
        evalValue = cat.includes("home") ? Number(stats.hst ?? 0) : cat.includes("away") ? Number(stats.ast ?? 0) : Number(stats.hst ?? 0) + Number(stats.ast ?? 0);
      } else if (cat.includes("shot")) {
        evalValue = cat.includes("home") ? Number(stats.home_shots ?? stats.hs ?? 0) : cat.includes("away") ? Number(stats.away_shots ?? stats.as ?? 0) : Number(stats.home_shots ?? stats.hs ?? 0) + Number(stats.away_shots ?? stats.as ?? 0);
      } else if (cat.includes("foul")) {
        evalValue = cat.includes("home") ? Number(stats.hf ?? 0) : cat.includes("away") ? Number(stats.af ?? 0) : Number(stats.hf ?? 0) + Number(stats.af ?? 0);
      } else {
        if (cat.includes("1h") || cat.includes("1st")) evalValue = cat.includes("home") ? hthg : cat.includes("away") ? htag : h1Goals;
        else if (cat.includes("2h") || cat.includes("2nd")) evalValue = cat.includes("home") ? shhg : cat.includes("away") ? shag : h2Goals;
        else evalValue = cat.includes("home") ? fthg : cat.includes("away") ? ftag : totalGoals;
      }

      if (evalValue === undefined || isNaN(evalValue)) return undefined;
      return isOver ? (evalValue > line ? "won" : "lost") : (evalValue < line ? "won" : "lost");
    }
  }

  // 13. 1X2 related markets 
  if (cat.includes("1x2") || cat.includes("match result")) {
    let homeMetric = fthg;
    let awayMetric = ftag;

    if (cat.includes("card")) {
      homeMetric = Number(stats.hy ?? 0) + Number(stats.hr ?? 0);
      awayMetric = Number(stats.ay ?? 0) + Number(stats.ar ?? 0);
    } else if (cat.includes("corner")) {
      homeMetric = Number(stats.hc ?? 0);
      awayMetric = Number(stats.ac ?? 0);
    } else if (cat.includes("shot target") || cat.includes("shots on target")) {
      homeMetric = Number(stats.hst ?? 0);
      awayMetric = Number(stats.ast ?? 0);
    } else if (cat.includes("shot")) {
      homeMetric = Number(stats.home_shots ?? stats.hs ?? 0);
      awayMetric = Number(stats.away_shots ?? stats.as ?? 0);
    } else if (cat.includes("foul")) {
      homeMetric = Number(stats.hf ?? 0);
      awayMetric = Number(stats.af ?? 0);
    }

    if (lbl === "home win" || lbl === "1" || lbl === "home") return homeMetric > awayMetric ? "won" : "lost";
    if (lbl === "draw" || lbl === "x") return homeMetric === awayMetric ? "won" : "lost";
    if (lbl === "away win" || lbl === "2" || lbl === "away") return homeMetric < awayMetric ? "won" : "lost";
  }

  // 14. Double Chance
  if (cat.includes("double chance")) {
    if (lbl === "home or draw" || lbl === "1x") return fthg >= ftag ? "won" : "lost";
    if (lbl === "home or away" || lbl === "12") return fthg !== ftag ? "won" : "lost";
    if (lbl === "draw or away" || lbl === "x2") return fthg <= ftag ? "won" : "lost";
  }

  // 15. Matrix Combinations
  if (cat.includes("matrix") || lbl.includes("&")) {
    const parts = lbl.split("&").map(p => p.trim());
    if (parts.length === 2) {
      const p1 = parts[0]; const p2 = parts[1];
      let p1Won = false; let p2Won = false;

      if (p1 === "1" || p1 === "home") p1Won = fthg > ftag; else if (p1 === "x" || p1 === "draw") p1Won = fthg === ftag; else if (p1 === "2" || p1 === "away") p1Won = fthg < ftag;
      else if (p1 === "1x") p1Won = fthg >= ftag; else if (p1 === "x2") p1Won = fthg <= ftag; else if (p1 === "12") p1Won = fthg !== ftag;

      if (p2 === "gg" || p2 === "yes") p2Won = fthg > 0 && ftag > 0; else if (p2 === "ng" || p2 === "ngg" || p2 === "no") p2Won = fthg === 0 || ftag === 0;
      else if (p2.startsWith("over ")) p2Won = totalGoals > parseFloat(p2.replace("over ", ""));
      else if (p2.startsWith("under ")) p2Won = totalGoals < parseFloat(p2.replace("under ", ""));

      return (p1Won && p2Won) ? "won" : "lost";
    }
  }

  return undefined;
}


// Parses a betting market path to derive its category
export function deriveCategory(path: string): string {
  if (path.startsWith("1x2::classifier")) return "Match Result (1X2)"
  if (path.includes("match_1h_over_under")) return "Total Goals (1st Half)"
  if (path.includes("match_2h_over_under")) return "Total Goals (2nd Half)"

  if (path.startsWith("goals::")) {
    if (path.includes("total_intervals")) return "Total Goals (Interval)"
    if (path.includes("home_intervals")) return "Home Goals (Interval)"
    if (path.includes("away_intervals")) return "Away Goals (Interval)"
    if (path.includes("::total::")) return "Total Goals"
    if (path.includes("::home::")) return "Home Goals"
    if (path.includes("::away::")) return "Away Goals"
  }

  if (path.startsWith("stats::")) {
    const statType = path.split("::")[1]
    const STAT_DISPLAY: Record<string, string> = { shots: "Shots", shots_target: "Shots On Target", corners: "Corners", fouls: "Fouls", cards: "Cards" }
    const formatted = STAT_DISPLAY[statType] ?? statType.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())
    if (path.includes("::1x2")) return `${formatted} (1X2)`
    if (path.includes("::match_over_under")) return `Total ${formatted}`
    if (path.includes("::home_over_under")) return `Home ${formatted}`
    if (path.includes("::away_over_under")) return `Away ${formatted}`
    return formatted
  }

  if (path.startsWith("halves::")) {
    if (path.includes("match_1h_over_under")) return "Total Goals (1st Half)"
    if (path.includes("match_2h_over_under")) return "Total Goals (2nd Half)"
    if (path.includes("home_1h")) return "Home Goals (1st Half)"
    if (path.includes("away_1h")) return "Away Goals (1st Half)"
    if (path.includes("home_2h")) return "Home Goals (2nd Half)"
    if (path.includes("away_2h")) return "Away Goals (2nd Half)"
    if (path.includes("goal_in_both_halves")) return "Goal In Both Halves"
    if (path.includes("highest_scoring_half")) return "Highest Scoring Half"
    if (path.includes("wins_both_halves")) return "To Win Both Halves"
    if (path.includes("wins_at_least_one_half")) return "To Win At Least One Half"
  }

  if (path.startsWith("handicaps::asian")) return "Asian Handicap"
  if (path.startsWith("handicaps::european")) return "European Handicap"
  if (path.startsWith("exact_defensive::win_to_nil")) return "Win To Nil"
  if (path.startsWith("exact_defensive::clean_sheet")) return "Clean Sheet"

  if (path.startsWith("matrix_combinations::")) {
    const last = path.split("::").pop() || ""
    if (/^1[2X]_|^X2_/.test(last)) return (/_and_gg$/.test(last) || /_and_ngg$/.test(last)) ? "Double Chance & GG" : "Double Chance & Total Goals"
    if (/^[1X2]_/.test(last)) return (/_and_gg$/.test(last) || /_and_ngg$/.test(last)) ? "Match Result & GG" : "Match Result & Total Goals"
    if (last === "gg_and_over_2.5") return "Both Teams To Score & Over 2.5"
    return "Matrix Combinations"
  }

  if (path.startsWith("btts::")) {
    if (path.includes("gg_or_over_2.5")) return "Both Teams To Score or Over 2.5"
    if (path.includes("gg_or_over_3.5")) return "Both Teams To Score or Over 3.5"
    if (path.includes("gg_and_over_2.5")) return "Both Teams To Score & Over 2.5"
    if (path.includes("gg_and_over_3.5")) return "Both Teams To Score & Over 3.5"
    return "Both Teams To Score"
  }

  if (path.startsWith("dnb::")) return "Draw No Bet"
  if (path.startsWith("double_chance")) return "Double Chance"
  if (path.startsWith("ht_or_ft")) return "Half Time or Full Time"
  
  return path.split("::")[0].replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())
}

// Parses a betting market path to derive its label
export function deriveLabel(path: string): string {
  const segs = path.split("::");
  const last = segs[segs.length - 1];
  const prev = segs.length > 1 ? segs[segs.length - 2] : "";

  if (last === "yes") return "Yes";
  if (last === "no") return "No";

  if (path.startsWith("1x2::classifier") || path.startsWith("ht_or_ft")) {
    return last.toUpperCase();
  }

  if (path.includes("::asian::")) {
    const m = path.match(/(home|away)_(plus|minus)_(\d+\.?\d*)/);
    if (m) return `${m[1] === "home" ? "Home" : "Away"} ${m[2] === "plus" ? "+" : "-"}${m[3]}`;
  }

  if (path.includes("::european::")) {
    const hcMatch = prev.match(/(home|away)_(plus|minus)_(\d+)/);
    if (hcMatch) {
      const sign = hcMatch[2];
      const val = hcMatch[3];
      const outcomeMap: Record<string, string> = { "1": "Home", "X": "Draw", "2": "Away" };
      const score = sign === "plus" ? `${val}:0` : `0:${val}`;
      return `${score} (${outcomeMap[last] ?? last})`;
    }
  }

  if (path.startsWith("dnb::")) {
    if (last === "home") return "1";
    if (last === "away") return "2";
    return last.charAt(0).toUpperCase() + last.slice(1);
  }

  if (path.startsWith("exact_defensive::")) return last.charAt(0).toUpperCase() + last.slice(1);

  if (path.startsWith("double_chance")) {
      if (last === "12") return "12";
      if (last === "1X") return "1X";
      if (last === "X2") return "X2";
  }

  if (path.includes("intervals")) {
    if (last === "1_to_2") return "1 - 2";
    if (last === "1_to_3") return "1 - 3";
    if (last === "1_to_4") return "1 - 4";
    if (last === "1_to_5") return "1 - 5";
    if (last === "1_to_6") return "1 - 6";
    if (last === "2_to_3") return "2 - 3";
    if (last === "2_to_4") return "2 - 4";
    if (last === "2_to_5") return "2 - 5";
    if (last === "2_to_6") return "2 - 6";
    if (last === "3_to_4") return "3 - 4";
    if (last === "3_to_5") return "3 - 5";
    if (last === "3_to_6") return "3 - 6";
    if (last === "4_to_5") return "4 - 5";
    if (last === "4_to_6") return "4 - 6";
    if (last === "5_to_6") return "5 - 6";
  }

  if (path.includes("highest_scoring_half")) {
    if (last === "1st") return "1st Half";
    if (last === "2nd") return "2nd Half";
    if (last === "draw") return "Draw";
  }

  if (last === "over" || last === "under") {
    let label = `${last.charAt(0).toUpperCase() + last.slice(1)} ${prev}`;
    if (path.includes("corners")) label += " Corners";
    if (path.includes("cards")) label += " Cards";
    return label;
  }

  if (path.startsWith("matrix_combinations::")) return last.replace(/_and_/g, " & ").replace(/_plus/g, "+").replace(/_/g, " ").toUpperCase();
  if (last === "1" || last === "X" || last === "2") return last;

  if (path.includes("wins_both_halves") || path.includes("wins_at_least_one_half")) {
    if (last.startsWith("home")) return "Home";
    if (last.startsWith("away")) return "Away";
  }

  return formatSnakeLabel(last);
}

// Converts a snake_case string to a more readable format
export function formatSnakeLabel(raw: string): string {
  const s = raw.replace(/_and_/g, " & ").replace(/_to_/g, " - ").replace(/_plus/g, "+").replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}

// Flattens a nested object into a single-level object with concatenated keys
export function flattenMarkets(
  obj: Record<string, unknown>,
  prefix = "",
  depth = 0,
): Record<string, number> {
  if (depth > 20) return {}
  const result: Record<string, number> = {}
  for (const [key, value] of Object.entries(obj)) {
    const path = prefix ? `${prefix}::${key}` : key
    if (value != null && typeof value === "object" && !Array.isArray(value)) {
      Object.assign(result, flattenMarkets(value as Record<string, unknown>, path, depth + 1))
    } else {
      let num: number
      if (typeof value === "number") num = value
      else if (typeof value === "string") {
        num = parseFloat(value)
        if (isNaN(num)) continue
      } else continue
      result[path] = Number(num.toFixed(2))
    }
  }
  return result
}