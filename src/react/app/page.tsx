"use client"

import { useEffect, useMemo, useState } from "react"
import { Activity, Loader2 } from "lucide-react"
import { isoForOffset } from "@/lib/betting/date-utils"
import { fetchSchedule } from "@/lib/betting/api"
import { mapScheduleToLeagues } from "@/lib/betting-data"
import type { League } from "@/lib/betting/types"
import { useFetchAnalysis } from "@/hooks/use-fetch-analysis"
import { DateNavigation } from "@/components/betting/date-navigation"
import { LeagueAccordion } from "@/components/betting/league-accordion"

export default function Page() {
  const [offset, setOffset] = useState(0)
  const [expandedMatchId, setExpandedMatchId] = useState<string | null>(null)
  const [leagues, setLeagues] = useState<League[]>([])
  const [scheduleLoading, setScheduleLoading] = useState(true)
  const [scheduleError, setScheduleError] = useState<string | null>(null)

  // Fetch schedule when offset changes
  useEffect(() => {
    let cancelled = false
    setScheduleLoading(true)
    setScheduleError(null)
    setExpandedMatchId(null)

    const targetDate = isoForOffset(offset)
    fetchSchedule(targetDate)
      .then((data) => {
        if (!cancelled) {
          setLeagues(mapScheduleToLeagues(data, offset))
          setScheduleLoading(false)
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setScheduleError(
            err instanceof Error ? err.message : "Failed to load schedule",
          )
          setScheduleLoading(false)
        }
      })

    return () => {
      cancelled = true
    }
  }, [offset])

  // Lazy-load match analysis only when a match is expanded
  const analysis = useFetchAnalysis(
    expandedMatchId ? Number(expandedMatchId) : null,
  )

  // Merge fetched analysis into the leagues state
  const displayLeagues = useMemo(() => {
    if (!analysis.data || !expandedMatchId) return leagues
    return leagues.map((league) => ({
      ...league,
      matches: league.matches.map((match) =>
        match.id === expandedMatchId
          ? { ...match, ...analysis.data }
          : match,
      ),
    }))
  }, [leagues, analysis.data, expandedMatchId])

  return (
    <main className="relative min-h-screen overflow-hidden bg-background text-foreground">
      <div className="relative mx-auto max-w-3xl px-4 py-8 sm:py-12">
        {/* Header */}
        <header className="mb-8 text-center">
          <div className="mb-3 inline-flex items-center gap-2 rounded-sm border border-white/[0.08] bg-white/[0.03] px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.18em] text-gray-500">
            <Activity className="h-3 w-3" />
            QuantumBet
          </div>
          <h1 className="mb-6 text-balance text-2xl font-bold tracking-tight text-foreground sm:text-3xl">
            Match Center
          </h1>
          <DateNavigation offset={offset} onChange={setOffset} />
        </header>

        {/* Loading state */}
        {scheduleLoading && (
          <div className="flex items-center justify-center py-16">
            <Loader2 className="h-5 w-5 animate-spin text-gray-500" />
            <span className="ml-2 text-sm text-gray-500">Loading schedule...</span>
          </div>
        )}

        {/* Error state */}
        {scheduleError && (
          <div className="rounded-sm border border-red-400/20 bg-red-400/[0.04] p-8 text-center">
            <p className="text-sm font-medium text-red-400">
              Failed to load schedule
            </p>
            <p className="mt-1 text-xs text-red-400/70">{scheduleError}</p>
          </div>
        )}

        {/* League list */}
        {!scheduleLoading && !scheduleError && displayLeagues.length > 0 && (
          <div className="space-y-3">
            {displayLeagues.map((league, i) => (
              <LeagueAccordion
                key={league.id}
                league={league}
                defaultOpen={i === 0}
                expandedMatchId={expandedMatchId}
                analysisLoading={analysis.loading}
                onExpandedMatchChange={setExpandedMatchId}
              />
            ))}
          </div>
        )}

        {/* Empty state */}
        {!scheduleLoading && !scheduleError && displayLeagues.length === 0 && (
          <div className="rounded-sm border border-white/[0.07] bg-white/[0.02] p-12 text-center">
            <p className="text-sm font-medium text-muted-foreground">
              No fixtures scheduled for this day.
            </p>
            <p className="mt-1 text-xs text-muted-foreground/70">
              Use the arrows to browse other dates.
            </p>
          </div>
        )}

        <footer className="mt-10 text-center text-xs text-muted-foreground/60">
          © 2026 QuantumBet. All rights reserved.
        </footer>
      </div>
    </main>
  )
}
