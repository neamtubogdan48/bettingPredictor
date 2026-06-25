"use client"

import { useState } from "react"
import { cn } from "@/lib/utils"
import type { H2HData, RecentMatch, StandingRow, MatchResult } from "@/lib/betting/types"
import { FormRow, SectionTitle, PillTabs, FormBadge } from "@/components/betting/primitives"

// Section 1: Standings 
function StandingsTable({
  standings,
  homeTeam,
  awayTeam,
}: {
  standings: StandingRow[]
  homeTeam: string
  awayTeam: string
}) {
  return (
    <div className="overflow-hidden rounded-sm border border-white/[0.06]">
      <table className="w-full">
        <thead>
          <tr className="bg-white/[0.03] text-[10px] uppercase tracking-[0.15em] text-gray-600">
            <th className="px-3 py-2 text-left font-semibold">#</th>
            <th className="px-3 py-2 text-left font-semibold">Team</th>
            <th className="px-2 py-2 text-center font-semibold">P</th>
            <th className="hidden px-2 py-2 text-center font-semibold sm:table-cell">W</th>
            <th className="hidden px-2 py-2 text-center font-semibold sm:table-cell">D</th>
            <th className="hidden px-2 py-2 text-center font-semibold sm:table-cell">L</th>
            <th className="px-2 py-2 text-center font-semibold">GD</th>
            <th className="px-3 py-2 text-center font-semibold">Pts</th>
          </tr>
        </thead>
        <tbody>
          {standings.map((row) => {
            const isActive = row.team === homeTeam || row.team === awayTeam
            return (
              <tr
                key={row.team}
                className={cn(
                  "border-t border-white/5 transition-colors",
                  isActive
                    ? "bg-white/[0.05] shadow-[inset_2px_0_0_0_rgba(255,255,255,0.2)]"
                    : "hover:bg-white/[0.02]",
                )}
              >
                <td className="px-3 py-2 text-[11px] tabular-nums text-gray-600">{row.pos}</td>
                <td
                  className={cn(
                    "px-3 py-2 text-xs font-semibold",
                    isActive ? "text-white" : "text-gray-300",
                  )}
                >
                  {row.team}
                </td>
                <td className="px-2 py-2 text-center text-[11px] tabular-nums text-gray-400">{row.played}</td>
                <td className="hidden px-2 py-2 text-center text-[11px] tabular-nums text-gray-400 sm:table-cell">{row.win}</td>
                <td className="hidden px-2 py-2 text-center text-[11px] tabular-nums text-gray-400 sm:table-cell">{row.draw}</td>
                <td className="hidden px-2 py-2 text-center text-[11px] tabular-nums text-gray-400 sm:table-cell">{row.loss}</td>
                <td className="px-2 py-2 text-center text-[11px] tabular-nums text-gray-400">{row.gf - row.ga}</td>
                <td className="px-3 py-2 text-center text-xs font-bold tabular-nums text-gray-200">
                  {row.points}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

// Section 2: Form 
function FormSection({
  homeTeam,
  awayTeam,
  homeForm,
  awayForm,
}: {
  homeTeam: string
  awayTeam: string
  homeForm: MatchResult[]
  awayForm: MatchResult[]
}) {
  return (
    <div className="space-y-3 rounded-sm border border-white/[0.06] bg-white/[0.02] p-3">
      {[
        { team: homeTeam, form: homeForm },
        { team: awayTeam, form: awayForm },
      ].map(({ team, form }) => (
        <div key={team} className="flex items-center justify-between gap-4">
          <span className="text-xs font-semibold text-gray-300">{team}</span>
          <FormRow form={form} />
        </div>
      ))}
    </div>
  )
}

// Section 3: H2H record 
function RecordSummary({
  record,
  homeTeam,
  awayTeam,
  history,
}: {
  record: H2HData["record"]
  homeTeam: string
  awayTeam: string
  history: H2HData["history"]
}) {
  const total = record.homeWins + record.draws + record.awayWins || 1
  const homePct = (record.homeWins / total) * 100
  const drawPct = (record.draws / total) * 100
  const awayPct = (record.awayWins / total) * 100

  return (
    <div className="space-y-4">
      {/* 3-column number display */}
      <div className="flex items-end justify-between">
        <div className="text-left">
          <div className="text-2xl font-bold tabular-nums text-emerald-400">{record.homeWins}</div>
          <div className="mt-0.5 text-[10px] font-semibold uppercase tracking-[0.18em] text-gray-500">
            {homeTeam} Wins
          </div>
        </div>
        <div className="text-center">
          <div className="text-2xl font-bold tabular-nums text-gray-400">{record.draws}</div>
          <div className="mt-0.5 text-[10px] font-semibold uppercase tracking-[0.18em] text-gray-500">
            Draws
          </div>
        </div>
        <div className="text-right">
          <div className="text-2xl font-bold tabular-nums text-sky-400">{record.awayWins}</div>
          <div className="mt-0.5 text-[10px] font-semibold uppercase tracking-[0.18em] text-gray-500">
            {awayTeam} Wins
          </div>
        </div>
      </div>

      {/* Segmented ratio bar */}
      <div className="flex h-2 w-full overflow-hidden rounded-full">
        <div className="h-full bg-emerald-400/70" style={{ width: `${homePct}%` }} />
        <div className="h-full bg-gray-600/80" style={{ width: `${drawPct}%` }} />
        <div className="h-full bg-sky-400/70" style={{ width: `${awayPct}%` }} />
      </div>
      <p className="text-[10px] text-gray-600">Since 2016</p>

      {/* Historical scorelines */}
       <div className="divide-y divide-white/[0.04] rounded-sm border border-white/[0.06] bg-white/[0.02]">
        {history.map((m, i) => {
          const homeWon = m.homeScore > m.awayScore;
          const awayWon = m.awayScore > m.homeScore;
          return (
            <div key={i} className="flex items-center gap-2 px-4 py-2">
              <span className="w-16 shrink-0 whitespace-nowrap text-[11px] text-gray-600">{m.date}</span>
              <span className={cn("flex-1 truncate text-right text-xs", homeWon ? "font-bold text-white" : "text-gray-300")}>
                {m.home}
              </span>
              <span className="shrink-0 rounded-sm border border-white/[0.08] bg-white/[0.04] px-2 py-0.5 text-center text-xs font-bold tabular-nums text-gray-200">
                {m.homeScore} – {m.awayScore}
              </span>
              <span className={cn("flex-1 truncate text-left text-xs", awayWon ? "font-bold text-white" : "text-gray-300")}>
                {m.away}
              </span>
              <span className="w-16 shrink-0" aria-hidden="true" />
            </div>
          )
        })}
      </div>
    </div>
  )
}

// Section 4: Last matches 
function RecentList({ matches, team }: { matches: RecentMatch[]; team: string }) {
  return (
    <div className="rounded-sm border border-white/[0.06] bg-white/[0.02]">
      <div className="border-b border-white/[0.05] px-4 py-2 text-[11px] font-semibold uppercase tracking-wider text-gray-500">
        {team}
      </div>
      <div className="divide-y divide-white/[0.04]">
        {matches.map((m, i) => {
          // Logic to determine which team won the match
          const homeWon = m.homeScore > m.awayScore;
          const awayWon = m.awayScore > m.homeScore;
          
          // Render the match row with conditional bolding based on the winner
          return (
            <div key={i} className="flex items-center gap-2 px-3 py-1.5">
              <FormBadge result={m.result} className="h-5 w-5 shrink-0 text-[10px]" />
              <span className="shrink-0 whitespace-nowrap text-[11px] text-gray-600">{m.date}</span>
              <span className="flex-1 min-w-0 truncate text-center text-xs text-gray-400">
                <span className={cn(homeWon ? "font-bold text-white" : "")}>{m.homeTeam}</span> 
                <span className="mx-1 text-gray-600">vs</span> 
                <span className={cn(awayWon ? "font-bold text-white" : "")}>{m.awayTeam}</span>
              </span>
              <span className="shrink-0 ml-auto text-xs font-semibold tabular-nums text-gray-300">
                {m.homeScore}–{m.awayScore}
              </span>
            </div>
          )
        })}
      </div>
    </div>
  )
}

type RecentView = "overall" | "location"

function LastMatchesSection({ h2h, homeTeam, awayTeam }: { h2h: H2HData; homeTeam: string; awayTeam: string }) {
  const [view, setView] = useState<RecentView>("overall")
  const homeMatches = view === "overall" ? h2h.homeRecentOverall : h2h.homeRecentLocation
  const awayMatches = view === "overall" ? h2h.awayRecentOverall : h2h.awayRecentLocation

  return (
    <div className="space-y-3">
      <PillTabs
        tabs={[
          { id: "overall", label: "Last 10 Overall" },
          { id: "location", label: "Last 10 Location" },
        ]}
        active={view}
        onChange={(id) => setView(id as RecentView)}
        size="sm"
        className="w-full"
      />
      <div className="grid gap-3 lg:grid-cols-2">
        <RecentList key={`home-${view}`} matches={homeMatches} team={`${homeTeam}${view === "location" ? " (Home)" : ""}`} />
        <RecentList key={`away-${view}`} matches={awayMatches} team={`${awayTeam}${view === "location" ? " (Away)" : ""}`} />
      </div>
    </div>
  )
}

export function H2HTab({
  h2h,
  homeTeam,
  awayTeam,
}: {
  h2h: H2HData
  homeTeam: string
  awayTeam: string
}) {
  if (!h2h || (h2h.history.length === 0 && h2h.standings.length === 0 && h2h.homeForm.length === 0)) {
    return (
      <div className="flex h-40 items-center justify-center text-sm text-gray-500">
        No records found
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <SectionTitle>League Standings</SectionTitle>
        <StandingsTable standings={h2h.standings} homeTeam={homeTeam} awayTeam={awayTeam} />
      </div>

      <div>
        <SectionTitle>Recent Form</SectionTitle>
        <FormSection homeTeam={homeTeam} awayTeam={awayTeam} homeForm={h2h.homeForm} awayForm={h2h.awayForm} />
      </div>

      <div>
        <SectionTitle>Head-to-Head Record</SectionTitle>
        <RecordSummary record={h2h.record} homeTeam={homeTeam} awayTeam={awayTeam} history={h2h.history} />
      </div>

      <div>
        <SectionTitle>Last 10 Matches</SectionTitle>
        <LastMatchesSection h2h={h2h} homeTeam={homeTeam} awayTeam={awayTeam} />
      </div>
    </div>
  )
}
