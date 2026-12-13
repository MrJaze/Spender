import Notice from './Notice.jsx'

/** Shown instead of data that is still loading or that failed to load. */
export default function LoadState({ error, onRetry }) {
  if (!error) {
    return (
      <div className="loading" role="status">
        <span className="spinner" aria-hidden="true" />
        Loading…
      </div>
    )
  }
  return (
    <div className="load-error">
      <Notice>{error}</Notice>
      <button type="button" className="button" onClick={onRetry}>
        Try again
      </button>
    </div>
  )
}
