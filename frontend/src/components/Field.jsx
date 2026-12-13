import { useId } from 'react'

export default function Field({ label, hint, error, ...input }) {
  const id = useId()
  const note = error || hint
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        aria-invalid={error ? true : undefined}
        aria-describedby={note ? `${id}-note` : undefined}
        {...input}
      />
      {note && (
        <p id={`${id}-note`} className={error ? 'field-note is-error' : 'field-note'}>
          {note}
        </p>
      )}
    </div>
  )
}
