import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api.js'

const TYPING_DELAY_MS = 200

export const NO_FILTERS = { search: '', tagIds: [] }

export function isFiltered({ search, tagIds }) {
  return search.trim() !== '' || tagIds.length > 0
}

/**
 * The expenses matching `filters`. `results` is { filters, expenses }, or null
 * before the first load. It keeps the previous results while new ones load, so
 * `results.filters` can lag behind `filters`.
 */
export function useExpenses(filters) {
  const [results, setResults] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [reloads, setReloads] = useState(0)
  const lastSearch = useRef(filters.search)

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller

    async function load() {
      const params = new URLSearchParams({ search: filters.search.trim() })
      filters.tagIds.forEach((id) => params.append('tag', id))
      try {
        const { expenses } = await api.get(`/expenses?${params}`, { signal })
        if (signal.aborted) return
        setResults({ filters, expenses })
      } catch (caught) {
        if (signal.aborted) return
        setError(caught.message)
      }
      setLoading(false)
    }

    setLoading(true)
    setError(null)
    // Wait for a pause while typing; react to everything else at once.
    const isTyping = lastSearch.current !== filters.search
    lastSearch.current = filters.search
    const timer = setTimeout(load, isTyping ? TYPING_DELAY_MS : 0)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [filters, reloads])

  const reload = useCallback(() => setReloads((count) => count + 1), [])

  return { results, loading, error, reload }
}
