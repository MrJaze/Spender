import Icon from './Icon.jsx'

export default function Notice({ type = 'error', children }) {
  return (
    <div className={`notice is-${type}`} role={type === 'error' ? 'alert' : 'status'}>
      <Icon name={type === 'error' ? 'alert' : 'check'} />
      <div>{children}</div>
    </div>
  )
}
