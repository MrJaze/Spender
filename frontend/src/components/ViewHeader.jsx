import Icon from './Icon.jsx'

export default function ViewHeader({ title, onBack, backLabel }) {
  return (
    <header className="view-header">
      <button type="button" className="icon-button" onClick={onBack} aria-label={backLabel}>
        <Icon name="back" />
      </button>
      <h1>{title}</h1>
    </header>
  )
}
