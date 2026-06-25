"use client"

import { useState } from "react"
import { cn } from "@/lib/utils"
import type { MarketSection } from "@/lib/betting/types"
import { Search, ChevronLeft, ChevronDown } from "lucide-react"

const FILTERS = ["All", "Goals", "Shots", "Corners", "Cards", "Halves", "Handicap", "Combos"] as const

function filterSection(section: MarketSection, filter: string): boolean {
  const t = section.title
  switch (filter) {
    case "All": return true
    case "Goals": 
      return (/Goals|Clean Sheet|Win To Nil/i.test(t)) && !/Half|&|Matrix|Corners|Cards|Shots|Fouls/i.test(t)
    case "Shots": return /Shots/i.test(t)
    case "Corners": return /Corners/i.test(t)
    case "Cards": return /Cards/i.test(t)
    case "Halves": return /Half|Halves/i.test(t)
    case "Handicap": return /Handicap/i.test(t)
    case "Combos": return /Matrix|&|Both/i.test(t)
    default: return true
  }
}

function getProbabilityGradientColor(probability: number): string {
  const ratio = probability / 100
  const hue = ratio * 120
  return `hsl(${hue}, 100%, 45%)`
}

function OfferRow({
  label,
  predicted,
  resultStatus,
  odds,
}: {
  label: string
  predicted?: number
  resultStatus?: "won" | "lost" | "void"
  odds?: number
}) {
  const isWon = resultStatus === "won"
  const isLost = resultStatus === "lost"
  const isVoid = resultStatus === "void"


  if (predicted == null) {
    return (
      <div
        className={cn(
          "rounded-sm border border-white/[0.05] bg-white/[0.02] p-3 transition-colors hover:bg-white/[0.035]",
          isLost && "opacity-60",
        )}
      >
        <span
          className={cn(
            "text-xs font-medium",
            isWon ? "text-emerald-400" : isLost ? "text-red-400" : "text-gray-300",
          )}
        >
          {label}
        </span>
        {odds != null && (
          <span className="text-gray-400 text-xs ml-2">({odds})</span>
        )}
      </div>
    )
  }

  const barColor = isWon
    ? "hsl(160, 84%, 39%)"
    : isLost
      ? "hsl(0, 91%, 54%)"
      : resultStatus === "void"
        ? "rgba(255, 255, 255, 0.15)"
        : getProbabilityGradientColor(predicted)

  return (
    <div
      className={cn(
        "rounded-sm border border-white/[0.05] bg-white/[0.02] p-3 transition-colors hover:bg-white/[0.035]",
        isLost && "opacity-60",
      )}
    >
      <div className="flex items-center justify-between gap-3">
        <span className="text-xs font-medium text-gray-300">
          {label}
          {odds != null && (
            <span className="text-gray-400 text-xs ml-2">({odds})</span>
          )}
        </span>
        <span
          className={cn(
            "text-[11px] font-semibold tabular-nums",
            isWon ? "text-emerald-400" : isLost ? "text-red-400" : "text-gray-400",
          )}
        >
          {predicted}%
        </span>
      </div>
      <div className="mt-2 h-1 w-full overflow-hidden rounded-full bg-white/[0.06]">
        <div
          className="h-full rounded-full"
          style={{ width: `${predicted}%`, backgroundColor: barColor }}
        />
      </div>
    </div>
  )
}

export function OddsTab({ odds }: { odds: MarketSection[] }) {
  const [activeFilter, setActiveFilter] = useState("All")
  const [isSearchActive, setIsSearchActive] = useState(false)
  const [searchQuery, setSearchQuery] = useState("")

  if (odds.length === 0) {
    return (
      <div className="py-10 text-center">
        <p className="text-sm text-gray-600">No odds found</p>
      </div>
    )
  }

  const filteredOdds = searchQuery.trim()
    ? odds.filter((s) => s.title.toLowerCase().includes(searchQuery.toLowerCase()))
    : odds.filter((s) => filterSection(s, activeFilter))

  return (
    <div>
      {isSearchActive ? (
        <div className="flex items-center gap-2 pb-4 border-b border-white/[0.05] mb-4">
          <button
            onClick={() => { setIsSearchActive(false); setSearchQuery("") }}
            className="text-gray-400 hover:text-white bg-white/[0.02] border border-white/[0.05] p-1.5 rounded-sm transition-colors"
          >
            <ChevronLeft className="h-3.5 w-3.5" />
          </button>
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search markets..."
            autoFocus
            className="bg-transparent border-none text-white text-sm focus:outline-none focus:ring-0 placeholder-gray-500 w-full"
          />
        </div>
      ) : (
        <div className="flex items-center overflow-x-auto gap-2 pb-4 border-b border-white/[0.05] mb-4">
          <button
            onClick={() => setIsSearchActive(true)}
            className="text-gray-400 hover:text-white bg-white/[0.02] border border-white/[0.05] p-1.5 rounded-sm transition-colors shrink-0"
          >
            <Search className="h-3.5 w-3.5" />
          </button>
          {FILTERS.map((f) => (
            <button
              key={f}
              onClick={() => setActiveFilter(f)}
              className={cn(
                "text-xs px-3 py-1.5 rounded-sm whitespace-nowrap transition-colors",
                "bg-white/[0.02] border border-white/[0.05] hover:bg-white/[0.05]",
                activeFilter === f
                  ? "text-white bg-white/[0.08] border-white/[0.15]"
                  : "text-gray-400",
              )}
            >
              {f}
            </button>
          ))}
        </div>
      )}

      {filteredOdds.length === 0 ? (
        <div className="py-10 text-center">
          <p className="text-sm text-gray-600">No markets available for this category.</p>
        </div>
      ) : (
        <div className="space-y-5">
          {filteredOdds.map((section) => {
            const headerLabel = section.predictedLabel ?? null
            return (
              <details key={`${section.title}::${section.offers[0]?.label ?? "empty"}`} open className="group">
                <summary className="mb-3 flex items-center justify-between cursor-pointer select-none list-none">
                  <h4 className="text-[10px] font-semibold uppercase tracking-[0.2em] text-gray-500 inline">
                    {section.title}
                  </h4>
                  <div className="flex items-center gap-2">
                    {headerLabel && (
                      <span className="text-[11px] font-semibold tabular-nums text-gray-600">
                        Predicted: {headerLabel}
                      </span>
                    )}
                    <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-[3px] border border-gray-600/40 text-gray-400 transition-transform duration-200 group-open:rotate-180 hover:border-white/[0.2] hover:text-gray-300">
                      <ChevronDown className="h-3 w-3" strokeWidth={2.5} />
                    </span>
                  </div>
                </summary>
                <div className="grid gap-2 sm:grid-cols-2">
                  {section.offers.map((offer) => (
                    <OfferRow
                      key={`${section.title}::${offer.label}`}
                      label={offer.label}
                      predicted={offer.predicted}
                      resultStatus={offer.resultStatus}
                      odds={offer.odds}
                    />
                  ))}
                </div>
              </details>
            )
          })}
        </div>
      )}
    </div>
  )
}
