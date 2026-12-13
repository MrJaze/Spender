import { useState } from 'react'

/**
 * State for a simple form. `submit` gets the values; an ApiError it throws is
 * shown as `error`, or next to the inputs if it names fields.
 */
export function useForm(initialValues, submit) {
  const [values, setValues] = useState(initialValues)
  const [fieldErrors, setFieldErrors] = useState({})
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(false)

  function field(name) {
    return {
      name,
      value: values[name],
      error: fieldErrors[name],
      onChange: (event) => {
        const { value } = event.target
        setValues((current) => ({ ...current, [name]: value }))
        setFieldErrors((current) => ({ ...current, [name]: undefined }))
        setDone(false)
      },
    }
  }

  async function onSubmit(event) {
    event.preventDefault()
    const form = event.currentTarget
    if (busy) return
    setBusy(true)
    setError(null)
    setFieldErrors({})
    setDone(false)
    try {
      await submit(values)
      setDone(true)
    } catch (caught) {
      const fields = caught.fields ?? {}
      setFieldErrors(fields)
      if (Object.keys(fields).length === 0) setError(caught)
      // After the errors have rendered: the first invalid field may be off screen.
      requestAnimationFrame(() => form.querySelector('[aria-invalid]')?.focus())
    } finally {
      setBusy(false)
    }
  }

  return { values, setValues, field, error, busy, done, onSubmit }
}
