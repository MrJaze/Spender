import { useState } from 'react'
import { api } from '../api.js'
import Button from '../components/Button.jsx'
import ConfirmDialog from '../components/ConfirmDialog.jsx'
import Field from '../components/Field.jsx'
import Icon from '../components/Icon.jsx'
import LoadState from '../components/LoadState.jsx'
import Notice from '../components/Notice.jsx'
import { TagPill } from '../components/Tags.jsx'
import ViewHeader from '../components/ViewHeader.jsx'
import { TAG_COLORS, tagStyle } from '../tagColors.js'
import { useForm } from '../useForm.js'

function nextColor(tags) {
  const unused = TAG_COLORS.find(({ color }) => !tags.some((tag) => tag.color === color))
  return (unused ?? TAG_COLORS[tags.length % TAG_COLORS.length]).color
}

/** `tags` is null until loaded. */
export default function TagsView({
  tags,
  loadError,
  onRetry,
  onTagSaved,
  onTagDeleted,
  onBack,
  backLabel,
}) {
  const [editingId, setEditingId] = useState(null)
  const [deleting, setDeleting] = useState(null)
  const [addedCount, setAddedCount] = useState(0)

  const header = <ViewHeader title="Manage tags" onBack={onBack} backLabel={backLabel} />
  if (!tags) {
    return (
      <main className="view">
        {header}
        <LoadState error={loadError} onRetry={onRetry} />
      </main>
    )
  }

  return (
    <main className="view">
      {header}

      <section className="card">
        <h2>New tag</h2>
        {/* A new key after each added tag gives a fresh form with the next color. */}
        <TagForm
          key={addedCount}
          autoFocus={addedCount > 0}
          initial={{ name: '', color: nextColor(tags) }}
          submitLabel="Add tag"
          onSubmit={async (values) => {
            onTagSaved((await api.post('/tags', values)).tag)
            setAddedCount((count) => count + 1)
          }}
        />
      </section>

      <section className="card">
        <h2>Your tags</h2>
        {tags.length === 0 && <p className="muted">No tags yet. Add your first one above.</p>}
        {tags.length > 0 && (
          <ul className="tag-list">
            {tags.map((tag) => (
              <li key={tag.id}>
                {editingId === tag.id ? (
                  <TagForm
                    autoFocus
                    initial={{ name: tag.name, color: tag.color }}
                    submitLabel="Save tag"
                    onCancel={() => setEditingId(null)}
                    onSubmit={async (values) => {
                      onTagSaved((await api.put(`/tags/${tag.id}`, values)).tag)
                      setEditingId(null)
                    }}
                  />
                ) : (
                  <div className="tag-row">
                    <TagPill tag={tag} />
                    <button
                      type="button"
                      className="icon-button push-right"
                      aria-label={`Edit ${tag.name}`}
                      onClick={() => setEditingId(tag.id)}
                    >
                      <Icon name="edit" />
                    </button>
                    <button
                      type="button"
                      className="icon-button is-danger"
                      aria-label={`Delete ${tag.name}`}
                      onClick={() => setDeleting(tag)}
                    >
                      <Icon name="trash" />
                    </button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>

      {deleting && (
        <ConfirmDialog
          title={`Delete "${deleting.name}"?`}
          confirmLabel="Delete"
          onCancel={() => setDeleting(null)}
          onConfirm={async () => {
            await api.delete(`/tags/${deleting.id}`)
            onTagDeleted(deleting.id)
            setDeleting(null)
          }}
        >
          It will be removed from all expenses. The expenses themselves stay.
        </ConfirmDialog>
      )}
    </main>
  )
}

function TagForm({ initial, autoFocus, submitLabel, onSubmit, onCancel }) {
  const form = useForm(initial, onSubmit)
  const { color } = form.values
  const isPreset = TAG_COLORS.some((preset) => preset.color === color)

  function setColor(next) {
    form.setValues((current) => ({ ...current, color: next }))
  }

  return (
    <form className="form" onSubmit={form.onSubmit} noValidate>
      {form.error && <Notice>{form.error.message}</Notice>}
      <Field
        label="Name"
        maxLength={30}
        autoComplete="off"
        autoFocus={autoFocus}
        {...form.field('name')}
      />
      <fieldset>
        <legend>Color</legend>
        <div className="color-grid">
          {TAG_COLORS.map((preset) => (
            <label key={preset.color} className="color-option" style={tagStyle(preset.color)}>
              <input
                type="radio"
                name="preset"
                aria-label={preset.label}
                checked={color === preset.color}
                onChange={() => setColor(preset.color)}
              />
              <span className="color-dot">
                <Icon name="check" />
              </span>
            </label>
          ))}
        </div>
        <label className="custom-color">
          <input type="color" value={color} onChange={(event) => setColor(event.target.value)} />
          {isPreset ? 'Custom color' : `Custom color (${color})`}
        </label>
      </fieldset>
      <div className="form-actions">
        {onCancel && (
          <button type="button" className="button is-secondary" onClick={onCancel}>
            Cancel
          </button>
        )}
        <Button type="submit" busy={form.busy}>
          {submitLabel}
        </Button>
      </div>
    </form>
  )
}
