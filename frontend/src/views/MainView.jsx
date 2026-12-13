import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { api } from '../api.js'
import { NO_FILTERS, useExpenses } from '../useExpenses.js'
import ExpenseView from './ExpenseView.jsx'
import OverviewView from './OverviewView.jsx'
import SettingsView from './SettingsView.jsx'
import TagsView from './TagsView.jsx'

const byName = (a, b) => a.name.localeCompare(b.name)

/** Everything behind the login: holds the user's data and switches views. */
export default function MainView({ user, onUserChange, onLogout }) {
  const [tags, setTags] = useState(null) // null until loaded
  const [tagsError, setTagsError] = useState(null)
  const [filters, setFilters] = useState(NO_FILTERS)
  const expenses = useExpenses(filters)
  const [view, setView] = useState('overview')
  const [openExpense, setOpenExpense] = useState(null) // null in the expense view = new
  const [tagsOpenedFrom, setTagsOpenedFrom] = useState('settings')
  const overviewScroll = useRef(0)

  async function loadTags() {
    setTagsError(null)
    try {
      setTags((await api.get('/tags')).tags.sort(byName))
    } catch (error) {
      setTagsError(error.message)
    }
  }

  useEffect(() => {
    loadTags()
  }, [])

  // Coming back to the overview returns to the same place in the list.
  useLayoutEffect(() => {
    window.scrollTo(0, view === 'overview' ? overviewScroll.current : 0)
  }, [view])

  function go(next) {
    if (view === 'overview') overviewScroll.current = window.scrollY
    setView(next)
  }

  function editExpense(expense) {
    setOpenExpense(expense)
    go('expense')
  }

  function manageTags() {
    setTagsOpenedFrom(view)
    go('tags')
  }

  function saveTag(tag) {
    setTags((current) => [...current.filter(({ id }) => id !== tag.id), tag].sort(byName))
  }

  function removeTag(id) {
    setTags((current) => current.filter((tag) => tag.id !== id))
    // New filters reload the expenses, which no longer have the tag.
    setFilters((current) => ({
      ...current,
      tagIds: current.tagIds.filter((tagId) => tagId !== id),
    }))
  }

  function leaveChangedExpense() {
    expenses.reload()
    go('overview')
  }

  if (view === 'settings') {
    return (
      <SettingsView
        user={user}
        onUserChange={onUserChange}
        onBack={() => go('overview')}
        onManageTags={manageTags}
        onLogout={onLogout}
      />
    )
  }

  const tagsView = view === 'tags' && (
    <TagsView
      tags={tags}
      loadError={tagsError}
      onRetry={loadTags}
      onTagSaved={saveTag}
      onTagDeleted={removeTag}
      onBack={() => go(tagsOpenedFrom)}
      backLabel={BACK_LABELS[tagsOpenedFrom]}
    />
  )
  if (view === 'expense' || (view === 'tags' && tagsOpenedFrom === 'expense')) {
    return (
      <>
        {/* Only hidden while creating tags, so what was typed isn't lost. */}
        <div hidden={view === 'tags'}>
          <ExpenseView
            expense={openExpense}
            tags={tags}
            tagsError={tagsError}
            onRetryTags={loadTags}
            onManageTags={manageTags}
            onSaved={leaveChangedExpense}
            onDeleted={leaveChangedExpense}
            onBack={() => go('overview')}
          />
        </div>
        {tagsView}
      </>
    )
  }
  if (tagsView) return tagsView

  return (
    <OverviewView
      tags={tags}
      results={expenses.results}
      loading={expenses.loading}
      error={tagsError ?? expenses.error}
      onRetry={() => {
        if (tagsError) loadTags()
        expenses.reload()
      }}
      filters={filters}
      onFiltersChange={setFilters}
      onOpenExpense={editExpense}
      onAddExpense={() => editExpense(null)}
      onManageTags={manageTags}
      onOpenSettings={() => go('settings')}
    />
  )
}

const BACK_LABELS = {
  settings: 'Back to account settings',
  overview: 'Back to overview',
  expense: 'Back to expense',
}
