import { useState } from 'react'
import { api } from '../api.js'
import Button from '../components/Button.jsx'
import ConfirmDialog from '../components/ConfirmDialog.jsx'
import Icon from '../components/Icon.jsx'
import LoadState from '../components/LoadState.jsx'
import Notice from '../components/Notice.jsx'
import { formatDateTime } from '../format.js'
import { useApiData } from '../useApiData.js'
import SettingsView from './SettingsView.jsx'

const USERS = { path: '/admin/users' }

/** What the admin sees after logging in, instead of expenses. */
export default function AdminView({ user, onUserChange, onLogout }) {
  const { loaded, error, reload } = useApiData(USERS)
  const [showSettings, setShowSettings] = useState(false)
  const [deleting, setDeleting] = useState(null)

  if (showSettings) {
    return (
      <SettingsView
        user={user}
        onUserChange={onUserChange}
        onBack={() => setShowSettings(false)}
        onLogout={onLogout}
      />
    )
  }

  const users = loaded?.data.users ?? []
  const active = users.filter((item) => !item.deleted_at)
  const deleted = users.filter((item) => item.deleted_at)

  return (
    <main className="view is-wide">
      <header className="view-header">
        <h1>Users</h1>
        <button
          type="button"
          className="icon-button push-right"
          onClick={() => setShowSettings(true)}
          aria-label="Account settings"
        >
          <Icon name="settings" />
        </button>
      </header>

      {(error || !loaded) && <LoadState error={error} onRetry={reload} />}

      {loaded && !error && (
        <>
          <section className="card">
            <h2>Active ({active.length})</h2>
            {active.length === 0 && <p className="muted">No users yet.</p>}
            <ul className="user-list">
              {active.map((item) => (
                <UserRow key={item.id} user={item}>
                  <button
                    type="button"
                    className="icon-button is-danger"
                    aria-label={`Delete ${item.username}`}
                    onClick={() => setDeleting(item)}
                  >
                    <Icon name="trash" />
                  </button>
                </UserRow>
              ))}
            </ul>
          </section>

          <section className="card">
            <h2>Graveyard ({deleted.length})</h2>
            <p className="muted">
              Deleted users can't log in. Their data is kept, and reviving brings everything back.
            </p>
            <ul className="user-list">
              {deleted.map((item) => (
                <UserRow key={item.id} user={item}>
                  <ReviveButton user={item} onRevived={reload} />
                </UserRow>
              ))}
            </ul>
          </section>
        </>
      )}

      {deleting && (
        <ConfirmDialog
          title={`Delete "${deleting.username}"?`}
          confirmLabel="Delete"
          onCancel={() => setDeleting(null)}
          onConfirm={async () => {
            await api.delete(`/admin/users/${deleting.id}`)
            setDeleting(null)
            reload()
          }}
        >
          This user is logged out everywhere and moves to the graveyard, where you can revive the
          account later.
        </ConfirmDialog>
      )}
    </main>
  )
}

function UserRow({ user, children }) {
  return (
    <li>
      <div className="user-name">
        <strong>{user.username}</strong>
        <span className="muted">{user.email}</span>
      </div>
      <dl>
        <LoginTime label="First login" value={user.first_login_at} />
        <LoginTime label="Last login" value={user.last_login_at} />
        {user.deleted_at && <LoginTime label="Deleted" value={user.deleted_at} />}
      </dl>
      <div className="user-action">{children}</div>
    </li>
  )
}

function LoginTime({ label, value }) {
  return (
    <div>
      <dt>{label}</dt>
      <dd>{value ? formatDateTime(value) : 'Unknown'}</dd>
    </div>
  )
}

function ReviveButton({ user, onRevived }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  async function revive() {
    setBusy(true)
    setError(null)
    try {
      await api.post(`/admin/users/${user.id}/revive`)
      onRevived()
    } catch (caught) {
      setError(caught.message)
      setBusy(false)
    }
  }

  return (
    <>
      {error && <Notice>{error}</Notice>}
      <Button
        className="is-secondary"
        busy={busy}
        onClick={revive}
        aria-label={`Revive ${user.username}`}
      >
        Revive
      </Button>
    </>
  )
}
