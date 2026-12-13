import { api } from '../api.js'
import AuthLayout from '../components/AuthLayout.jsx'
import Button from '../components/Button.jsx'
import Field from '../components/Field.jsx'
import Notice from '../components/Notice.jsx'
import { useForm } from '../useForm.js'

export default function LoginView({ notice, onLogin, onNavigate }) {
  const form = useForm({ identifier: '', password: '' }, async (values) => {
    const { user } = await api.post('/auth/login', values)
    onLogin(user)
  })

  return (
    <AuthLayout
      title="Log in"
      footer={
        <>
          New here?{' '}
          <button type="button" className="link" onClick={() => onNavigate('register')}>
            Create an account
          </button>
        </>
      }
    >
      <form className="form" onSubmit={form.onSubmit} noValidate>
        {notice && !form.error && <Notice type="success">{notice}</Notice>}
        {form.error && <Notice>{form.error.message}</Notice>}
        <Field
          label="Email or username"
          autoComplete="username"
          autoCapitalize="none"
          spellCheck={false}
          {...form.field('identifier')}
        />
        <Field
          label="Password"
          type="password"
          autoComplete="current-password"
          {...form.field('password')}
        />
        <Button type="submit" busy={form.busy}>
          Log in
        </Button>
        <button type="button" className="link centered" onClick={() => onNavigate('forgot')}>
          Forgot your password?
        </button>
      </form>
    </AuthLayout>
  )
}
