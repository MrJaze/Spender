/**
 * A button that runs an API call. While busy it shows a spinner and ignores
 * clicks; it isn't `disabled`, because that would drop the keyboard focus.
 */
export default function Button({ busy = false, className = '', onClick, children, ...props }) {
  function handleClick(event) {
    if (busy) event.preventDefault()
    else onClick?.(event)
  }

  return (
    <button
      type="button"
      {...props}
      className={`button ${className}`}
      aria-disabled={busy || undefined}
      onClick={handleClick}
    >
      {busy && <span className="spinner" aria-hidden="true" />}
      {children}
    </button>
  )
}
