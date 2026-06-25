export const MAX_DAY_OFFSET = 7

// Returns an ISO date string for a given offset from the current date
export function isoForOffset(offset: number): string {
  const d = new Date()
  d.setHours(0, 0, 0, 0)
  d.setDate(d.getDate() + offset)

  const year = d.getFullYear()
  const month = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

// Formats an ISO date string into a long, human-readable format
export function formatLongDate(iso: string): string {
  const d = new Date(`${iso}T00:00:00`)
  return d.toLocaleDateString("en-US", {
    weekday: "long",
    month: "short",
    day: "numeric",
    year: "numeric",
  })
}

// Formats an ISO date string into a short, human-readable format
export function formatShortDate(iso: string): string {
  const d = new Date(`${iso}T00:00:00`)
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric" })
}

// Formats an ISO date string into a short format with the day and month
export function formatDateDDMM(raw: string | null | undefined): string {
  const s = raw?.slice(0, 10)
  if (!s || s.length < 10) return ""
  return `${s.slice(8, 10)}.${s.slice(5, 7)}`
}

// Formats an ISO date string into a short format with the day, month, and year
export function formatDateDDMMYYYY(raw: string | null | undefined): string {
  const s = raw?.slice(0, 10)
  if (!s || s.length < 10) return ""
  return `${s.slice(8, 10)}.${s.slice(5, 7)}.${s.slice(0, 4)}`
}
