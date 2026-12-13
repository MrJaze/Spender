import { useMemo } from 'react'
import { useApiData } from './useApiData.js'

const TYPING_DELAY_MS = 200

export const NO_FILTERS = { search: '', tagIds: [] }

export function isFiltered({ search, tagIds }) {
  return search.trim() !== '' || tagIds.length > 0
}

// Wait for a pause while typing; react to everything else at once.
const getDelay = (previous, next) =>
  previous.filters.search === next.filters.search ? 0 : TYPING_DELAY_MS

/**
 * The expenses matching `filters`. `results` is { filters, expenses }, or null
 * before the first load; `results.filters` are the filters that were applied.
 */
export function useExpenses(filters) {
  const request = useMemo(() => {
    const params = new URLSearchParams({ search: filters.search.trim() })
    filters.tagIds.forEach((id) => params.append('tag', id))
    return { path: `/expenses?${params}`, filters }
  }, [filters])
  const { loaded, ...state } = useApiData(request, getDelay)

  const results = useMemo(
    () => loaded && { filters: loaded.request.filters, expenses: loaded.data.expenses },
    [loaded],
  )
  return { results, ...state }
}
