"use client"

import { useState, useEffect } from "react"
import { ChevronLeft, ChevronRight } from "lucide-react"
import { cn } from "@/lib/utils"
import { formatLongDate, isoForOffset, MAX_DAY_OFFSET } from "@/lib/betting/date-utils"

function relativeLabel(offset: number): string {
  if (offset === 0) return "Today"
  if (offset === -1) return "Yesterday"
  if (offset === 1) return "Tomorrow"
  return offset > 0 ? `In ${offset} days` : `${Math.abs(offset)} days ago`
}

export function DateNavigation({
  offset,
  onChange,
}: {
  offset: number
  onChange: (next: number) => void
}) {
  const [isMounted, setIsMounted] = useState(false)

  useEffect(() => {
    setIsMounted(true)
  }, [])

  const canPrev = offset > -MAX_DAY_OFFSET
  const canNext = offset < MAX_DAY_OFFSET

  return (
    <div className="flex items-center justify-center gap-3 sm:gap-6">
      <NavButton
        label="Previous day"
        disabled={!canPrev}
        onClick={() => canPrev && onChange(offset - 1)}
      >
        <ChevronLeft className="h-5 w-5" />
      </NavButton>

      <div className="min-w-[200px] text-center sm:min-w-[280px]">
        <div className="text-[10px] font-semibold uppercase tracking-[0.22em] text-gray-500 h-[14px]">
          {isMounted ? relativeLabel(offset) : ""}
        </div>
        <div className="text-base font-bold text-foreground sm:text-xl">
          {formatLongDate(isoForOffset(offset))}
        </div>
      </div>

      <NavButton
        label="Next day"
        disabled={!canNext}
        onClick={() => canNext && onChange(offset + 1)}
      >
        <ChevronRight className="h-5 w-5" />
      </NavButton>
    </div>
  )
}

function NavButton({
  children,
  label,
  disabled,
  onClick,
}: {
  children: React.ReactNode
  label: string
  disabled?: boolean
  onClick: () => void
}) {
  return (
    <button
      type="button"
      aria-label={label}
      disabled={disabled}
      onClick={onClick}
      className={cn(
        "flex h-9 w-9 items-center justify-center rounded-sm border border-white/10 bg-white/[0.03] text-gray-400 transition-colors duration-150",
        disabled
          ? "cursor-not-allowed opacity-20"
          : "hover:border-white/[0.18] hover:bg-white/[0.06] hover:text-white active:scale-95",
      )}
    >
      {children}
    </button>
  )
}
