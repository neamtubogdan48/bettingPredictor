"use client"

import { memo } from "react"
import { ChevronDown, Loader2 } from "lucide-react"
import { cn } from "@/lib/utils"
import type { Match } from "@/lib/betting/types"
import { AnalyticsPanel } from "@/components/betting/analytics-panel"

function getRelativeDateLabel(date: string): string {
  const today = new Date()
  today.setHours(0, 0, 0, 0)

  const matchDate = new Date(date)
  matchDate.setHours(0, 0, 0, 0)

  const diffTime = matchDate.getTime() - today.getTime()
  const diffDays = diffTime / (1000 * 3600 * 24)

  if (diffDays === 0) return "Today"
  if (diffDays === -1) return "Yesterday"
  if (diffDays === 1) return "Tomorrow"

  return matchDate.toLocaleDateString("en-US", { month: "short", day: "numeric" })
}

export const MatchCard = memo(function MatchCard({
  match,
  isExpanded,
  analysisLoading = false,
  onToggleExpanded,
}: {
  match: Match
  isExpanded: boolean
  analysisLoading?: boolean
  onToggleExpanded: (expanded: boolean) => void
}) {
  const relativeDateLabel = getRelativeDateLabel(match.date)

  return (
    <div className="relative overflow-hidden rounded-xl border border-white/[0.07] bg-white/[0.025] transition-colors duration-200 hover:border-white/[0.12] hover:bg-white/[0.035]">

      <div className="p-4 sm:p-5">
        {/* Date & time badge */}
        <div className="mb-4 flex justify-center">
          <span className="rounded-sm border border-white/8 bg-white/[0.03] px-3 py-1 text-[11px] font-medium tabular-nums tracking-wide text-gray-500">
            {relativeDateLabel} · {match.time}
          </span>
        </div>

        {/* Teams */}
        <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-3 sm:gap-5">
          <div className="text-right text-sm font-bold leading-tight text-foreground sm:text-base">
            {match.homeTeam}
          </div>
          {(() => {
            // Display the score if available, otherwise show "VS"
            if (match.homeScore != null && match.awayScore != null) {
              return (
                <div className="flex items-center gap-2 rounded-[3px] border border-gray-500/30 bg-gray-500/[0.08] px-3 py-1.5 text-sm font-extrabold tabular-nums tracking-wide text-gray-200">
                  <span>{match.homeScore}</span>
                  <span className="text-gray-500/50">-</span>
                  <span>{match.awayScore}</span>
                </div>
              )
            }
            return (
              <div className="flex h-10 w-10 items-center justify-center rounded-[3px] border border-white/10 bg-white/[0.04] text-xs font-bold tracking-widest text-gray-400">
                VS
              </div>
            )
          })()}

          <div className="text-left text-sm font-bold leading-tight text-foreground sm:text-base">
            {match.awayTeam}
          </div>
        </div>

        {/* Details toggle */}
        <button
          type="button"
          onClick={() => onToggleExpanded(!isExpanded)}
          aria-expanded={isExpanded}
          className="mt-4 flex w-full items-center justify-center gap-2 rounded-sm border border-white/10 bg-[#111111] py-2 text-xs font-semibold uppercase tracking-wider text-gray-300 transition-colors duration-150 hover:border-white/[0.18] hover:bg-[#1a1a1a] hover:text-white active:scale-[0.99]"
        >
          {isExpanded ? "Hide Details" : "Details"}
          <ChevronDown
            className={cn("h-4 w-4 transition-transform duration-300", isExpanded && "rotate-180")}
          />
        </button>

        {isExpanded && analysisLoading && (
          <div className="mt-4 flex items-center justify-center gap-2 border-t border-white/[0.06] pt-4">
            <Loader2 className="h-4 w-4 animate-spin text-gray-500" />
            <span className="text-xs text-gray-500">Loading analysis...</span>
          </div>
        )}
        {isExpanded && !analysisLoading && <AnalyticsPanel match={match} />}
      </div>
    </div>
  )
});
