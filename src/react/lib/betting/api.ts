import type { ScheduleResponse, AnalysisResponse } from "./types"

const API_BASE = process.env.NEXT_PUBLIC_API_URL

// Fetch data from the API endpoint
async function apiFetch<T>(path: string): Promise<T> {
  const endpoint = `${API_BASE}${path}`
  
  const res = await fetch(endpoint, {
    headers: {
      "Accept": "application/json",
    },
  })
  if (!res.ok) {
    const body = await res.text().catch(() => "")
    throw new Error(`API ${res.status}: ${body || res.statusText}`)
  }
  return res.json()
}

// Fetch the schedule for a given date
export async function fetchSchedule(targetDate: string): Promise<ScheduleResponse> {
  return apiFetch<ScheduleResponse>(`/schedule?target_date=${targetDate}`)
}

// Fetch the match analysis for a given fixture ID
export async function fetchMatchAnalysis(fixtureId: number): Promise<AnalysisResponse> {
  return apiFetch<AnalysisResponse>(`/fixtures/${fixtureId}/analysis/`)
}
