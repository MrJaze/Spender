import { useEffect, useId, useRef, useState } from 'react'
import Button from './Button.jsx'
import Notice from './Notice.jsx'

/** Modal question; stays open with a message if `onConfirm` fails. */
export default function ConfirmDialog({ title, children, confirmLabel, onConfirm, onCancel }) {
  const ref = useRef(null)
  const titleId = useId()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!ref.current.open) ref.current.showModal()
  }, [])

  async function confirm() {
    setBusy(true)
    setError(null)
    try {
      await onConfirm()
    } catch (caught) {
      setError(caught.message)
      setBusy(false)
    }
  }

  return (
    <dialog
      ref={ref}
      className="dialog"
      aria-labelledby={titleId}
      // Esc: not while the request runs, or its error would have nowhere to go.
      onCancel={(event) => busy && event.preventDefault()}
      onClose={onCancel}
    >
      <h2 id={titleId}>{title}</h2>
      <p className="muted">{children}</p>
      {error && <Notice>{error}</Notice>}
      <div className="dialog-actions">
        <button
          type="button"
          className="button is-secondary"
          onClick={onCancel}
          disabled={busy}
        >
          Cancel
        </button>
        <Button className="is-danger" busy={busy} onClick={confirm}>
          {confirmLabel}
        </Button>
      </div>
    </dialog>
  )
}
