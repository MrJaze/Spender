import { useEffect, useState } from 'react'
import { api } from '../api.js'
import Button from '../components/Button.jsx'
import ConfirmDialog from '../components/ConfirmDialog.jsx'
import Field from '../components/Field.jsx'
import LoadState from '../components/LoadState.jsx'
import Notice from '../components/Notice.jsx'
import { TagPicker } from '../components/Tags.jsx'
import ViewHeader from '../components/ViewHeader.jsx'
import { centsToInput, today } from '../format.js'
import { useForm } from '../useForm.js'

/** Adds a new expense, or edits `expense` if it is given. `tags` is null until loaded. */
export default function ExpenseView({
  expense,
  tags,
  tagsError,
  onRetryTags,
  onManageTags,
  onSaved,
  onDeleted,
  onBack,
}) {
  const [confirming, setConfirming] = useState(false)
  const form = useForm(
    {
      title: expense?.title ?? '',
      amount: expense ? centsToInput(expense.amount_cents) : '',
      date: expense?.date ?? today(),
      tag_ids: expense?.tag_ids ?? [],
    },
    async (values) => {
      if (expense) await api.put(`/expenses/${expense.id}`, values)
      else await api.post('/expenses', values)
      onSaved()
    },
  )
  const { setValues } = form

  // Tags can be deleted in the tags view while this form is still open behind it.
  useEffect(() => {
    if (!tags) return
    setValues((current) => ({
      ...current,
      tag_ids: current.tag_ids.filter((id) => tags.some((tag) => tag.id === id)),
    }))
  }, [tags, setValues])

  return (
    <main className="view">
      <ViewHeader
        title={expense ? 'Edit expense' : 'Add expense'}
        onBack={onBack}
        backLabel="Back without saving"
      />
      <form className="form" onSubmit={form.onSubmit} noValidate>
        <section className="card">
          <Field
            label="Title"
            maxLength={100}
            autoComplete="off"
            autoFocus={!expense}
            {...form.field('title')}
          />
          <div className="field-pair">
            <Field
              label="Amount in €"
              inputMode="decimal"
              placeholder="0,00"
              autoComplete="off"
              {...form.field('amount')}
            />
            <Field label="Date" type="date" {...form.field('date')} />
          </div>
        </section>
        <section className="card">
          <h2>Tags</h2>
          {!tags && <LoadState error={tagsError} onRetry={onRetryTags} />}
          {tags?.length === 0 && (
            <p className="muted">
              No tags yet.{' '}
              <button type="button" className="link" onClick={onManageTags}>
                Create tags
              </button>{' '}
              to group your expenses. What you entered here is kept.
            </p>
          )}
          {tags?.length > 0 && (
            <TagPicker
              label="Tags"
              tags={tags}
              selectedIds={form.values.tag_ids}
              onChange={(tag_ids) => setValues((current) => ({ ...current, tag_ids }))}
            />
          )}
        </section>
        {form.error && <Notice>{form.error.message}</Notice>}
        <Button type="submit" className="is-big" busy={form.busy}>
          Save
        </Button>
        {expense && (
          <button type="button" className="button is-danger-text" onClick={() => setConfirming(true)}>
            Delete expense
          </button>
        )}
      </form>

      {confirming && (
        <ConfirmDialog
          title={`Delete "${expense.title}"?`}
          confirmLabel="Delete"
          onCancel={() => setConfirming(false)}
          onConfirm={async () => {
            await api.delete(`/expenses/${expense.id}`)
            onDeleted()
          }}
        >
          This can't be undone.
        </ConfirmDialog>
      )}
    </main>
  )
}
