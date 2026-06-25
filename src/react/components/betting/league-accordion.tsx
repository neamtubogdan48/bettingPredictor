"use client"

import { memo, useState } from "react"
import { ChevronRight } from "lucide-react"
import { cn } from "@/lib/utils"
import type { League } from "@/lib/betting/types"
import { MatchCard } from "@/components/betting/match-card"

export const LeagueAccordion = memo(function LeagueAccordion({
  league,
  defaultOpen = false,
  expandedMatchId,
  analysisLoading = false,
  onExpandedMatchChange,
}: {
  league: League
  defaultOpen?: boolean
  expandedMatchId: string | null
  analysisLoading?: boolean
  onExpandedMatchChange: (id: string | null) => void
}) {
  const [open, setOpen] = useState(defaultOpen)

  return (
    <div className="overflow-hidden rounded-xl border border-white/[0.07] bg-white/[0.02]">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="flex w-full items-center gap-3 px-4 py-3.5 text-left transition-colors hover:bg-white/[0.03]"
      >
        <span className="text-2xl leading-none flex items-center justify-center" aria-hidden="true">
          <span className={`fi fi-${league.flag} fis rounded-full overflow-hidden`} />
        </span>
        <span className="flex flex-col">
          <span className="text-xs font-semibold uppercase tracking-wider text-gray-200">{league.name}</span>
          <span className="text-[11px] text-gray-500">{league.country}</span>
        </span>

        <span className="ml-auto flex items-center gap-2">
          <span className="rounded-sm border border-white/8 bg-white/[0.03] px-2 py-0.5 text-[11px] tabular-nums text-gray-600">
            {league.matches.length}
          </span>
          <span
            className={cn(
              "flex items-center gap-1 text-xs font-medium tracking-wide transition-colors",
              open ? "text-gray-300" : "text-gray-500",
            )}
          >
            {open ? "Hide" : "Matches"}
            <ChevronRight
              className={cn("h-4 w-4 transition-transform duration-300", open && "rotate-90")}
            />
          </span>
        </span>
      </button>

      {open && (
        <div className="space-y-3 border-t border-white/10 p-3 sm:p-4">
          {league.matches.map((match) => (
            <MatchCard
              key={match.id}
              match={match}
              isExpanded={expandedMatchId === match.id}
              analysisLoading={
                expandedMatchId === match.id ? analysisLoading : false
              }
              onToggleExpanded={(isExpanded) => onExpandedMatchChange(isExpanded ? match.id : null)}
            />
          ))}
        </div>
      )}
    </div>
  )
});
