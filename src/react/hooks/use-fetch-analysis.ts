"use client"

import { useState, useEffect } from "react"
import type { Match } from "@/lib/betting/types"
import { fetchMatchAnalysis } from "@/lib/betting/api"
import { mapAnalysisToMatchStats } from "@/lib/betting-data"

// Fetches match analysis data for a given fixture ID
export function useFetchAnalysis(fixtureId: number | null): {
  data: Partial<Match> | null
  loading: boolean
  error: string | null
} {
  const [data, setData] = useState<Partial<Match> | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (fixtureId === null) {
      setData(null)
      setLoading(false)
      setError(null)
      return
    }

    let cancelled = false
    setLoading(true)
    setError(null)
    setData(null)

    fetchMatchAnalysis(fixtureId)
      .then((raw) => {
        if (!cancelled) {
          setData(mapAnalysisToMatchStats(raw))
          setLoading(false)
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(
            err instanceof Error ? err.message : "Failed to load match analysis",
          )
          setLoading(false)
        }
      })

    return () => {
      cancelled = true
    }
  }, [fixtureId])

  return { data, loading, error }
}
