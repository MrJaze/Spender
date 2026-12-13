import Icon from './Icon.jsx'

export default function AuthLayout({ title, intro, children, footer }) {
  return (
    <main className="auth">
      <div className="brand">
        <span className="brand-mark">
          <Icon name="bars" size={22} />
        </span>
        Spender
      </div>
      <section className="card">
        <h1>{title}</h1>
        {intro && <p className="muted">{intro}</p>}
        {children}
      </section>
      {footer && <p className="auth-footer">{footer}</p>}
    </main>
  )
}
