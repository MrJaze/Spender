import { formatCents, formatMonth } from '../format.js'
import LoadState from './LoadState.jsx'
import { TagPill, UntaggedPill } from './Tags.jsx'

/**
 * This month's total and sums per tag. Always covers the whole month, whatever
 * the list below is filtered by. `summary` is useApiData of /stats/current-month.
 */
export default function MonthSummary({ summary, tags }) {
  const { loaded, loading, error, reload } = summary
  if (error || !loaded) {
    return (
      <section className="card">
        <LoadState error={error} onRetry={reload} />
      </section>
    )
  }

  const { month, count, total_cents, buckets } = loaded.data
  // A tag can be missing for a moment, after it was deleted and before the reload.
  const rows = buckets
    .map(({ tag_id, amount_cents }) => ({
      tagId: tag_id,
      tag: tags.find((tag) => tag.id === tag_id),
      amount_cents,
    }))
    .filter(({ tagId, tag }) => tagId === null || tag)

  return (
    <section className="card summary" aria-busy={loading}>
      <div>
        <h2>Total this month</h2>
        <p className="total-amount">{formatCents(total_cents)}</p>
        <p className="muted">
          {formatMonth(month)} · {count} {count === 1 ? 'expense' : 'expenses'}
        </p>
      </div>
      {rows.length > 0 && (
        <ul className="breakdown">
          {rows.map(({ tagId, tag, amount_cents }) => (
            <li key={tagId ?? 'untagged'}>
              {tag ? <TagPill tag={tag} /> : <UntaggedPill />}
              <span className="amount">{formatCents(amount_cents)}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
