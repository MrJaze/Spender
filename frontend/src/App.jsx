import { useEffect, useLayoutEffect, useState } from 'react'
import { api, setAuthRequiredHandler } from './api.js'
import LoadState from './components/LoadState.jsx'
import { applyAppearance } from './theme.js'
import AdminView from './views/AdminView.jsx'
import ForgotPasswordView from './views/ForgotPasswordView.jsx'
import LoginView from './views/LoginView.jsx'
import MainView from './views/MainView.jsx'
import RegisterView from './views/RegisterView.jsx'
import ResetPasswordView from './views/ResetPasswordView.jsx'

export default function App() {
  // undefined = still loading, null = logged out
  const [user, setUser] = useState(undefined)
  const [loadError, setLoadError] = useState(null)
  const [authView, setAuthView] = useState('login')
  const [loginNotice, setLoginNotice] = useState(null)
  const [resetToken, setResetToken] = useState(() =>
    new URLSearchParams(window.location.search).get('reset_token'),
  )

  async function loadUser() {
    setLoadError(null)
    try {
      setUser((await api.get('/auth/me')).user)
    } catch (error) {
      setLoadError(error.message)
    }
  }

  function showLogin(notice = null) {
    setUser(null)
    setAuthView('login')
    setLoginNotice(notice)
  }

  useEffect(() => {
    setAuthRequiredHandler(() => showLogin('Your session has ended. Please log in again.'))
    loadUser()
  }, [])

  // Before paint, so the app never flashes in the wrong colors.
  useLayoutEffect(() => {
    applyAppearance(user ?? undefined)
  }, [user?.theme, user?.accent])

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [authView])

  function logIn(loggedInUser) {
    setLoginNotice(null)
    setUser(loggedInUser)
  }

  function navigateAuth(next) {
    setLoginNotice(null)
    setAuthView(next)
  }

  function leaveReset() {
    window.history.replaceState(null, '', window.location.pathname)
    setResetToken(null)
  }

  if (resetToken) {
    return (
      <ResetPasswordView
        token={resetToken}
        onCancel={leaveReset}
        onDone={() => {
          leaveReset()
          showLogin('Password changed. Log in with your new password.')
        }}
        onRequestNew={() => {
          leaveReset()
          setUser(null)
          setAuthView('forgot')
        }}
      />
    )
  }

  if (user === undefined) {
    return (
      <main className="view">
        <LoadState error={loadError} onRetry={loadUser} />
      </main>
    )
  }

  if (user === null) {
    if (authView === 'register') {
      return <RegisterView onLogin={logIn} onNavigate={navigateAuth} />
    }
    if (authView === 'forgot') return <ForgotPasswordView onNavigate={navigateAuth} />
    return <LoginView notice={loginNotice} onLogin={logIn} onNavigate={navigateAuth} />
  }

  const HomeView = user.is_admin ? AdminView : MainView
  return (
    <HomeView
      key={user.id}
      user={user}
      // The session may end while a request is running; then there's no user to update.
      onUserChange={(update) => setUser((current) => current && update(current))}
      onLogout={() => showLogin()}
    />
  )
}
