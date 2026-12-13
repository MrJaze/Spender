import { api } from '../api.js'
import AuthLayout from '../components/AuthLayout.jsx'
import Button from '../components/Button.jsx'
import Field from '../components/Field.jsx'
import Notice from '../components/Notice.jsx'
import { useForm } from '../useForm.js'

export default function RegisterView({ onLogin, onNavigate }) {
  const form = useForm(
    { username: '', email: '', password: '', confirm_password: '' },
    async (values) => {
      const { user } = await api.post('/auth/register', values)
      onLogin(user)
    },
  )

  return (
    <AuthLayout
      title="Create an account"
      footer={
        <>
          Already have an account?{' '}
          <button type="button" className="link" onClick={() => onNavigate('login')}>
            Log in
          </button>
        </>
      }
    >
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
        <Field
          label="Password"
          type="password"
          autoComplete="new-password"
          hint="At least 8 characters."
          {...form.field('password')}
        />
        <Field
          label="Confirm password"
          type="password"
          autoComplete="new-password"
          {...form.field('confirm_password')}
        />
        <Button type="submit" busy={form.busy}>
          Create account
        </Button>
      </form>
    </AuthLayout>
  )
}
