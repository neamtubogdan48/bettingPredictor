"use client"

import { cn } from "@/lib/utils"
import type { MatchResult } from "@/lib/betting/types"

export function GlassCard({
  className,
  children,
}: {
  className?: string
  children: React.ReactNode
}) {
  return (
    <div className={cn("glass rounded-2xl border border-white/10", className)}>
      {children}
    </div>
  )
}

export function PillTabs<T extends string>({
  tabs,
  active,
  onChange,
  size = "md",
  className,
}: {
  tabs: { id: T; label: string }[]
  active: T
  onChange: (id: T) => void
  size?: "sm" | "md"
  className?: string
}) {
  return (
    <div
      className={cn(
        "inline-flex items-center gap-0 border-b border-white/10",
        className,
      )}
    >
      {tabs.map((tab) => {
        const isActive = tab.id === active
        return (
          <button
            key={tab.id}
            type="button"
            onClick={() => onChange(tab.id)}
            className={cn(
              "relative font-semibold tracking-wide transition-colors duration-150",
              size === "sm" ? "px-3 pb-2 pt-1 text-xs" : "px-4 pb-2.5 pt-1 text-sm",
              isActive
                ? "text-foreground after:absolute after:inset-x-0 after:bottom-[-1px] after:h-px after:bg-white"
                : "text-gray-500 hover:text-gray-300",
            )}
          >
            {tab.label}
          </button>
        )
      })}
    </div>
  )
}

const RESULT_STYLES: Record<MatchResult, string> = {
  W: "bg-emerald-400/15 text-emerald-400 border-emerald-400/25",
  D: "bg-white/5 text-gray-500 border-white/10",
  L: "bg-rose-400/15 text-rose-400 border-rose-400/25",
}

// Rounded square badge showing a single W/D/L result.
export function FormBadge({ result, className }: { result: MatchResult; className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex h-7 w-7 items-center justify-center rounded-md border text-xs font-bold",
        RESULT_STYLES[result],
        className,
      )}
    >
      {result}
    </span>
  )
}

// Renders a row of the last-5 form badges
export function FormRow({ form }: { form: MatchResult[] }) {
  return (
    <div className="flex items-center gap-1.5">
      {form.map((r, i) => (
        <FormBadge key={i} result={r} />
      ))}
    </div>
  )
}

// Section heading used across analytics tabs
export function SectionTitle({ children }: { children: React.ReactNode }) {
  return (
    <h4 className="mb-3 text-[10px] font-semibold uppercase tracking-[0.2em] text-gray-500">
      {children}
    </h4>
  )
}
