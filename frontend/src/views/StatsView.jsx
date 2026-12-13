import { useMemo, useState } from 'react'
import LoadState from '../components/LoadState.jsx'
import Segmented from '../components/Segmented.jsx'
import { TagPicker, TagPill, UntaggedPill } from '../components/Tags.jsx'
import ViewHeader from '../components/ViewHeader.jsx'
import { formatCents, formatPeriod, today } from '../format.js'
import { useApiData } from '../useApiData.js'

const GRANULARITIES = [
  { id: 'day', label: 'Day' },
  { id: 'week', label: 'Week' },
  { id: 'month', label: 'Month' },
  { id: 'year', label: 'Year' },
]
// Years of single days would make a slow page, so older rows are shown on request.
const ROWS_PER_PAGE = 100

/** `tags` is null until loaded. */
export default function StatsView({ tags, tagsError, onRetryTags, onAddExpense, onBack }) {
  return (
    <main className="view is-wide">
      <ViewHeader title="Statistics" onBack={onBack} backLabel="Back to overview" />
      {tags ? (
        <Stats tags={tags} onAddExpense={onAddExpense} />
      ) : (
        <LoadState error={tagsError} onRetry={onRetryTags} />
      )}
    </main>
  )
}

function Stats({ tags, onAddExpense }) {
  const [granularity, setGranularity] = useState('month')
  const [tagIds, setTagIds] = useState(() => tags.map((tag) => tag.id))
  const [visibleRows, setVisibleRows] = useState(ROWS_PER_PAGE)
  const day = today()

  const request = useMemo(() => {
    const params = new URLSearchParams({ granularity, tags: tagIds.join(','), today: day })
    return { path: `/stats?${params}` }
  }, [granularity, tagIds, day])
  const { loaded, loading, error, reload } = useApiData(request)

  const allSelected = tagIds.length === tags.length
  const rows = loaded?.data.rows ?? []

  function changeGranularity(next) {
    setGranularity(next)
    setVisibleRows(ROWS_PER_PAGE)
  }

  return (
    <>
      <section className="card">
        <Segmented
          legend="Show by"
          name="granularity"
          options={GRANULARITIES}
          value={granularity}
          onChange={changeGranularity}
        />
        {tags.length > 0 && (
          <div className="stats-tags">
            <div className="stats-tags-header">
              <h2>Tags</h2>
              <button
                type="button"
                className="link"
                onClick={() => setTagIds(allSelected ? [] : tags.map((tag) => tag.id))}
              >
                {allSelected ? 'Deselect all' : 'Select all'}
              </button>
            </div>
            <TagPicker
              label="Tags shown as columns"
              tags={tags}
              selectedIds={tagIds}
              onChange={setTagIds}
            />
          </div>
        )}
      </section>

      {(error || !loaded) && <LoadState error={error} onRetry={reload} />}

      {loaded && !error && rows.length === 0 && (
        <section className="card empty">
          <h2>Nothing to count yet</h2>
          <p className="muted">Your statistics start with your first expense.</p>
          <button type="button" className="button" onClick={onAddExpense}>
            Add an expense
          </button>
        </section>
      )}

      {loaded && !error && rows.length > 0 && (
        <>
          <StatsTable
            data={loaded.data}
            rows={rows.slice(0, visibleRows)}
            tags={tags}
            loading={loading}
          />
          {rows.length > visibleRows && (
            <button
              type="button"
              className="button is-secondary"
              onClick={() => setVisibleRows((count) => count + ROWS_PER_PAGE)}
            >
              Show older ({rows.length - visibleRows} more)
            </button>
          )}
          <p className="hint">
            Total counts every expense once, including those with tags that aren't selected. Expenses
            with several tags count in each of their columns.
          </p>
        </>
      )}
    </>
  )
}

function StatsTable({ data, rows, tags, loading }) {
  const { granularity, tag_ids } = data
  return (
    // Focusable, so it can be scrolled with the keyboard.
    <div
      className="stats-table"
      role="region"
      aria-label="Statistics table"
      aria-busy={loading}
      tabIndex={0}
    >
      <table>
        <thead>
          <tr>
            <th scope="col">Period</th>
            {tag_ids.map((id) => (
              <th key={id} scope="col">
                <TagPill tag={tags.find((tag) => tag.id === id)} />
              </th>
            ))}
            <th scope="col">
              <UntaggedPill />
            </th>
            <th scope="col">Total</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.start}>
              <th scope="row">{formatPeriod(row.start, granularity)}</th>
              {row.tag_cents.map((cents, index) => (
                <AmountCell key={tag_ids[index]} cents={cents} />
              ))}
              <AmountCell cents={row.untagged_cents} />
              <AmountCell cents={row.total_cents} />
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function AmountCell({ cents }) {
  return cents === 0 ? <td className="is-empty">–</td> : <td>{formatCents(cents)}</td>
}
