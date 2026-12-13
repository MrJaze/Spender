import Icon from '../components/Icon.jsx'
import LoadState from '../components/LoadState.jsx'
import MonthSummary from '../components/MonthSummary.jsx'
import { TagPicker, TagPill } from '../components/Tags.jsx'
import { formatCents, formatDay } from '../format.js'
import { isFiltered, NO_FILTERS } from '../useExpenses.js'

/**
 * `tags` and `results` are null until loaded. `filters` is what the user picked,
 * `results.filters` what the shown expenses were filtered by (see useExpenses).
 */
export default function OverviewView({
  tags,
  summary,
  results,
  loading,
  error,
  onRetry,
  filters,
  onFiltersChange,
  onOpenExpense,
  onAddExpense,
  onManageTags,
  onOpenStats,
  onOpenSettings,
}) {
  const loaded = tags !== null && results !== null
  const hasNone = loaded && results.expenses.length === 0 && !isFiltered(results.filters)
  const isNewUser = hasNone && !isFiltered(filters)

  return (
    <main className="view has-fab">
      <header className="view-header">
        <h1>Overview</h1>
        <button
          type="button"
          className="icon-button push-right"
          onClick={onOpenStats}
          aria-label="Statistics"
        >
          <Icon name="bars" />
        </button>
        <button
          type="button"
          className="icon-button"
          onClick={onOpenSettings}
          aria-label="Account settings"
        >
          <Icon name="settings" />
        </button>
      </header>

      {!loaded && <LoadState error={error} onRetry={onRetry} />}

      {loaded && <MonthSummary summary={summary} tags={tags} />}

      {loaded && !isNewUser && (
        <>
          <div className="search">
            <Icon name="search" />
            <input
              type="search"
              placeholder="Search by title"
              aria-label="Search by title"
              value={filters.search}
              onChange={(event) => onFiltersChange({ ...filters, search: event.target.value })}
            />
          </div>
          {tags.length > 0 ? (
            <TagPicker
              scroll
              label="Filter by tags"
              tags={tags}
              selectedIds={filters.tagIds}
              onChange={(tagIds) => onFiltersChange({ ...filters, tagIds })}
            />
          ) : (
            <p className="muted">
              No tags yet.{' '}
              <button type="button" className="link" onClick={onManageTags}>
                Create tags
              </button>{' '}
              to group your expenses.
            </p>
          )}
        </>
      )}

      {loaded && error && <LoadState error={error} onRetry={onRetry} />}

      {isNewUser && !loading && !error && (
        <section className="card empty">
          <span className="empty-mark">
            <Icon name="bars" size={28} />
          </span>
          <h2>No expenses yet</h2>
          <p className="muted">Add your first one and it will show up here.</p>
          <button type="button" className="button" onClick={onAddExpense}>
            Add an expense
          </button>
          {tags.length === 0 && (
            <button type="button" className="link" onClick={onManageTags}>
              Create tags first
            </button>
          )}
        </section>
      )}

      {loaded && !error && !isNewUser && (
        <p className="list-status" role="status">
          {results.expenses.length} {isFiltered(results.filters) && 'matching '}
          {results.expenses.length === 1 ? 'expense' : 'expenses'}
          {loading && <span className="spinner" aria-hidden="true" />}
        </p>
      )}
      {loaded && !error && !isNewUser && (
        <ExpenseList
          results={results}
          tags={tags}
          loading={loading}
          onOpenExpense={onOpenExpense}
          onClearFilters={() => onFiltersChange(NO_FILTERS)}
        />
      )}

      <button type="button" className="fab" onClick={onAddExpense} aria-label="Add expense">
        <Icon name="plus" size={28} />
      </button>
    </main>
  )
}

function ExpenseList({ results, tags, loading, onOpenExpense, onClearFilters }) {
  if (results.expenses.length === 0) {
    return (
      <section className="card empty" aria-busy={loading}>
        <span className="empty-mark">
          <Icon name="search" size={28} />
        </span>
        <h2>No matching expenses</h2>
        <p className="muted">Try another search or fewer tags.</p>
        <button type="button" className="link" onClick={onClearFilters}>
          Clear search and filters
        </button>
      </section>
    )
  }

  return groupByDay(results.expenses).map(([day, expenses]) => (
    <section key={day} className="day">
      <h2>{formatDay(day)}</h2>
      <ul className="card expense-list">
        {expenses.map((expense) => (
          <li key={expense.id}>
            <button type="button" className="expense" onClick={() => onOpenExpense(expense)}>
              <span className="expense-title" title={expense.title}>
                {expense.title}
              </span>
              <span className="expense-tags">
                {tags
                  .filter((tag) => expense.tag_ids.includes(tag.id))
                  .map((tag) => (
                    <TagPill key={tag.id} tag={tag} />
                  ))}
              </span>
              <span className="amount">{formatCents(expense.amount_cents)}</span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  ))
}

/** Expects expenses sorted by date; returns [[day, expenses], ...]. */
function groupByDay(expenses) {
  const groups = new Map()
  for (const expense of expenses) {
    if (!groups.has(expense.date)) groups.set(expense.date, [])
    groups.get(expense.date).push(expense)
  }
  return [...groups]
}
