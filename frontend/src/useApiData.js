import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api.js'

/**
 * Loads `request.path` and loads again whenever `request` changes, so memoize it.
 *
 * `loaded` is { request, data }, or null before the first load. It keeps the
 * previous data while new data loads, so `loaded.request` can lag behind `request`.
 *
 * `getDelay(previousRequest, request)` can postpone a load by some milliseconds.
 */
export function useApiData(request, getDelay) {
  const [loaded, setLoaded] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [reloads, setReloads] = useState(0)
  const previous = useRef(request)

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller

    async function load() {
      try {
        const data = await api.get(request.path, { signal })
        if (signal.aborted) return
        setLoaded({ request, data })
      } catch (caught) {
        if (signal.aborted) return
        setError(caught.message)
      }
      setLoading(false)
    }

    setLoading(true)
    setError(null)
    const timer = setTimeout(load, getDelay?.(previous.current, request) ?? 0)
    previous.current = request
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [request, reloads]) // getDelay only matters when one of these changes

  const reload = useCallback(() => setReloads((count) => count + 1), [])

  return { loaded, loading, error, reload }
}
