import { useRef, useState } from 'react'
import { api } from '../api.js'
import Button from '../components/Button.jsx'
import Field from '../components/Field.jsx'
import Icon from '../components/Icon.jsx'
import Notice from '../components/Notice.jsx'
import ViewHeader from '../components/ViewHeader.jsx'
import { ACCENTS, THEMES } from '../theme.js'
import { useForm } from '../useForm.js'

export default function SettingsView({ user, onUserChange, onBack, onManageTags, onLogout }) {
  const [logoutError, setLogoutError] = useState(null)
  const [loggingOut, setLoggingOut] = useState(false)

  async function logout() {
    setLogoutError(null)
    setLoggingOut(true)
    try {
      await api.post('/auth/logout')
      onLogout()
    } catch (error) {
      setLogoutError(error.message)
      setLoggingOut(false)
    }
  }

  return (
    <main className="view">
      <ViewHeader title="Account settings" onBack={onBack} backLabel="Back to overview" />
      <AppearanceCard user={user} onUserChange={onUserChange} />
      <button type="button" className="card card-link" onClick={onManageTags}>
        <span>
          <strong>Manage tags</strong>
          <span className="muted">Add, rename, recolor or delete</span>
        </span>
        <Icon name="chevron" />
      </button>
      <ProfileCard user={user} onUserChange={onUserChange} />
      <PasswordCard username={user.username} />
      {logoutError && <Notice>{logoutError}</Notice>}
      <Button className="is-secondary" busy={loggingOut} onClick={logout}>
        Log out
      </Button>
    </main>
  )
}

function AppearanceCard({ user, onUserChange }) {
  const [error, setError] = useState(null)
  // Requests are sent one after another, so the last choice is the one stored.
  const queue = useRef(Promise.resolve())

  function change(key, value) {
    const previous = user[key]
    if (value === previous) return
    setError(null)
    onUserChange((current) => ({ ...current, [key]: value }))
    queue.current = queue.current.then(async () => {
      try {
        await api.patch('/account', { [key]: value })
      } catch (caught) {
        setError(caught.message)
        // Undo, unless another option was picked in the meantime.
        onUserChange((current) =>
          current[key] === value ? { ...current, [key]: previous } : current,
        )
      }
    })
  }

  return (
    <section className="card">
      <h2>Appearance</h2>
      {error && <Notice>{error}</Notice>}
      <fieldset>
        <legend>Color theme</legend>
        <div className="segmented">
          {THEMES.map(({ id, label }) => (
            <label key={id}>
              <input
                type="radio"
                name="theme"
                checked={user.theme === id}
                onChange={() => change('theme', id)}
              />
              <span>{label}</span>
            </label>
          ))}
        </div>
      </fieldset>
      <fieldset>
        <legend>Accent color</legend>
        <div className="swatches">
          {ACCENTS.map(({ id, label }) => (
            // data-accent gives each swatch its own accent variables.
            <label key={id} data-accent={id}>
              <input
                type="radio"
                name="accent"
                checked={user.accent === id}
                onChange={() => change('accent', id)}
              />
              <span className="swatch">
                <Icon name="check" size={22} />
              </span>
              {label}
            </label>
          ))}
        </div>
      </fieldset>
    </section>
  )
}

function ProfileCard({ user, onUserChange }) {
  const form = useForm({ username: user.username, email: user.email }, async (values) => {
    const { user: saved } = await api.patch('/account', values)
    const { username, email } = saved
    form.setValues({ username, email })
    onUserChange((current) => ({ ...current, username, email }))
  })

  return (
    <section className="card">
      <h2>Profile</h2>
      <form className="form" onSubmit={form.onSubmit} noValidate>
        {form.error && <Notice>{form.error.message}</Notice>}
        <Field
          label="Username"
          autoComplete="username"
          autoCapitalize="none"
          spellCheck={false}
          {...form.field('username')}
        />
        <Field label="Email" type="email" autoComplete="email" {...form.field('email')} />
        {form.done && <Notice type="success">Profile saved.</Notice>}
        <Button type="submit" busy={form.busy}>
          Save profile
        </Button>
      </form>
    </section>
  )
}

const EMPTY_PASSWORDS = { current_password: '', password: '', confirm_password: '' }

function PasswordCard({ username }) {
  const form = useForm(EMPTY_PASSWORDS, async (values) => {
    await api.post('/account/password', values)
    form.setValues(EMPTY_PASSWORDS)
  })

  return (
    <section className="card">
      <h2>Password</h2>
      <form className="form" onSubmit={form.onSubmit} noValidate>
        {form.error && <Notice>{form.error.message}</Notice>}
        {/* Tells password managers which account this is. */}
        <input type="text" autoComplete="username" value={username} readOnly hidden />
        <Field
          label="Current password"
          type="password"
          autoComplete="current-password"
          {...form.field('current_password')}
        />
        <Field
          label="New password"
          type="password"
          autoComplete="new-password"
          hint="At least 8 characters. Other devices will be logged out."
          {...form.field('password')}
        />
        <Field
          label="Confirm new password"
          type="password"
          autoComplete="new-password"
          {...form.field('confirm_password')}
        />
        {form.done && <Notice type="success">Password changed.</Notice>}
        <Button type="submit" busy={form.busy}>
          Change password
        </Button>
      </form>
    </section>
  )
}
