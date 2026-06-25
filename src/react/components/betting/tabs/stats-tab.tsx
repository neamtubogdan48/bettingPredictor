"use client"

import { useState } from "react"
import type { StatsBlock, TeamStat } from "@/lib/betting/types"
import { PillTabs } from "@/components/betting/primitives"

type StatView = "season" | "location" | "predicted" | "actual"

// A single comparison row: home value | label | away value with a dual bar
function StatComparison({ stat }: { stat: TeamStat }) {
  const total = stat.home + stat.away || 1
  const homePct = (stat.home / total) * 100
  const unit = stat.unit ?? ""
  return (
    <div className="py-2">
      <div className="mb-1.5 flex items-center justify-between">
        <span className="w-14 text-right text-xs font-semibold tabular-nums text-emerald-400">
          {stat.home}
          {unit}
        </span>
        <span className="text-[10px] font-semibold uppercase tracking-[0.15em] text-gray-500">
          {stat.label}
        </span>
        <span className="w-14 text-xs font-semibold tabular-nums text-sky-400">
          {stat.away}
          {unit}
        </span>
      </div>
      {/* dual-segment progress bar - left = home (emerald), right = away (sky) */}
      <div className="flex h-1 w-full overflow-hidden rounded-full bg-white/[0.05]">
        <div
          className="h-full rounded-l-full bg-emerald-400/60"
          style={{ width: `${homePct}%` }}
        />
        <div
          className="h-full rounded-r-full bg-sky-400/60"
          style={{ width: `${100 - homePct}%` }}
        />
      </div>
    </div>
  )
}

export function StatsTab({
  stats,
  homeTeam,
  awayTeam,
}: {
  stats: StatsBlock
  homeTeam: string
  awayTeam: string
}) {
  const tabs: { id: StatView; label: string }[] = stats.actual
    ? [
        { id: "actual", label: "Match Stats" },
        { id: "predicted", label: "Predicted Stats" },
      ]
    : [
        { id: "season", label: "Season Average" },
        { id: "location", label: "Location Average" },
        { id: "predicted", label: "Predicted Stats" },
      ]

  const [view, setView] = useState<StatView>(stats.actual ? "actual" : "season")

  if (!stats || (stats.seasonAverage.length === 0 && stats.locationAverage.length === 0 && !stats.actual?.length)) {
    return (
      <div className="flex h-40 items-center justify-center text-sm text-gray-500">
        No stats found
      </div>
    )
  }

  const rows: TeamStat[] =
    view === "actual"
      ? (stats.actual ?? [])
      : view === "season"
        ? stats.seasonAverage
        : view === "location"
          ? stats.locationAverage
          : stats.predicted

  const caption =
    view === "actual"
      ? "Actual match results"
      : view === "location"
        ? `${homeTeam} home stats vs ${awayTeam} away stats`
        : view === "predicted"
          ? "Model-projected metrics for this matchup"
          : "Full-season averages across all competitions"

  return (
    <div>
      <PillTabs tabs={tabs} active={view} onChange={setView} size="sm" className="w-full" />

      <div className="mb-3 mt-4 flex items-center justify-between">
        <span className="text-[11px] font-semibold text-emerald-400">{homeTeam}</span>
        <span className="text-[10px] text-gray-600">{caption}</span>
        <span className="text-[11px] font-semibold text-sky-400">{awayTeam}</span>
      </div>

      <div className="divide-y divide-white/[0.04] rounded-sm border border-white/[0.05] bg-white/[0.02] px-4">
        {rows.map((stat) => (
          <StatComparison key={stat.label} stat={stat} />
        ))}
      </div>
    </div>
  )
}
