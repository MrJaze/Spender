import { api } from '../api.js'
import AuthLayout from '../components/AuthLayout.jsx'
import Button from '../components/Button.jsx'
import Field from '../components/Field.jsx'
import Notice from '../components/Notice.jsx'
import { useForm } from '../useForm.js'

export default function ResetPasswordView({ token, onDone, onCancel, onRequestNew }) {
  const form = useForm({ password: '', confirm_password: '' }, async (values) => {
    await api.post('/auth/reset-password', { ...values, token })
    onDone()
  })

  return (
    <AuthLayout
      title="Set a new password"
      intro="You'll be logged out on all devices."
      footer={
        <button type="button" className="link" onClick={onCancel}>
          Cancel
        </button>
      }
    >
      <form className="form" onSubmit={form.onSubmit} noValidate>
        {form.error && (
          <Notice>
            {form.error.message}{' '}
            {form.error.code === 'invalid_token' && (
              <button type="button" className="link" onClick={onRequestNew}>
                Request a new link
              </button>
            )}
          </Notice>
        )}
        <Field
          label="New password"
          type="password"
          autoComplete="new-password"
          hint="At least 8 characters."
          {...form.field('password')}
        />
        <Field
          label="Confirm new password"
          type="password"
          autoComplete="new-password"
          {...form.field('confirm_password')}
        />
        <Button type="submit" busy={form.busy}>
          Save new password
        </Button>
      </form>
    </AuthLayout>
  )
}
