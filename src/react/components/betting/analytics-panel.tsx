"use client"

import { useState } from "react"
import type { Match } from "@/lib/betting/types"
import { PillTabs } from "@/components/betting/primitives"
import { OddsTab } from "@/components/betting/tabs/odds-tab"
import { StatsTab } from "@/components/betting/tabs/stats-tab"
import { H2HTab } from "@/components/betting/tabs/h2h-tab"

type Tab = "odds" | "stats" | "h2h"

const TABS: { id: Tab; label: string }[] = [
  { id: "odds", label: "Odds" },
  { id: "stats", label: "Stats" },
  { id: "h2h", label: "H2H" },
]

export function AnalyticsPanel({ match }: { match: Match }) {
  const [tab, setTab] = useState<Tab>("odds")

  return (
    <div className="mt-4 border-t border-white/[0.06] pt-4">
      <div className="mb-5">
        <PillTabs tabs={TABS} active={tab} onChange={setTab} className="w-full" />
      </div>

      {tab === "odds" && <OddsTab odds={match.odds} />}
      {tab === "stats" && (
        <StatsTab stats={match.stats} homeTeam={match.homeTeam} awayTeam={match.awayTeam} />
      )}
      {tab === "h2h" && (
        <H2HTab h2h={match.h2h} homeTeam={match.homeTeam} awayTeam={match.awayTeam} />
      )}
    </div>
  )
}
