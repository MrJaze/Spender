import { api } from '../api.js'
import AuthLayout from '../components/AuthLayout.jsx'
import Button from '../components/Button.jsx'
import Field from '../components/Field.jsx'
import Notice from '../components/Notice.jsx'
import { useForm } from '../useForm.js'

export default function ForgotPasswordView({ onNavigate }) {
  const form = useForm({ email: '' }, (values) => api.post('/auth/forgot-password', values))

  return (
    <AuthLayout
      title="Forgot your password?"
      intro="Enter your account's email and we'll send you a link to set a new password."
      footer={
        <button type="button" className="link" onClick={() => onNavigate('login')}>
          Back to log in
        </button>
      }
    >
      <form className="form" onSubmit={form.onSubmit} noValidate>
        {form.error && <Notice>{form.error.message}</Notice>}
        {form.done && (
          <Notice type="success">
            If there's an account for {form.values.email.trim()}, a reset link is on its way. It
            works for 1 hour.
          </Notice>
        )}
        <Field label="Email" type="email" autoComplete="email" {...form.field('email')} />
        <Button type="submit" busy={form.busy}>
          {form.done ? 'Send again' : 'Send reset link'}
        </Button>
      </form>
    </AuthLayout>
  )
}
