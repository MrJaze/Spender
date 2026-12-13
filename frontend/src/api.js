const TIMEOUT_MS = 20_000

export class ApiError extends Error {
  constructor(message, { code, fields } = {}) {
    super(message)
    this.code = code
    this.fields = fields ?? {}
  }
}

let onAuthRequired = () => {}

/** Register what happens when the server says the session is gone. */
export function setAuthRequiredHandler(handler) {
  onAuthRequired = handler
}

/** Every failure is thrown as an ApiError whose message can be shown to the user. */
async function request(method, path, body, signal) {
  const controller = new AbortController()
  let timedOut = false
  const timer = setTimeout(() => {
    timedOut = true
    controller.abort()
  }, TIMEOUT_MS)
  signal?.addEventListener('abort', () => controller.abort())

  let response
  let data
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    })
    const text = await response.text()
    data = parseJson(text)
  } catch {
    if (timedOut) {
      throw new ApiError(
        method === 'GET'
          ? 'The server is taking too long to answer. Please try again.'
          : 'The server is taking too long to answer. Reload the page to see if your change was saved.',
      )
    }
    throw new ApiError("Can't reach the server. Check your connection and try again.")
  } finally {
    clearTimeout(timer)
  }

  if (response.ok && data) return data
  if (data?.code === 'auth_required') onAuthRequired()
  // No JSON means the error came from a proxy rather than from the API.
  throw new ApiError(data?.error ?? "The server isn't responding. Try again in a moment.", data ?? {})
}

function parseJson(text) {
  try {
    return JSON.parse(text)
  } catch {
    return null
  }
}

export const api = {
  get: (path, { signal } = {}) => request('GET', path, undefined, signal),
  post: (path, body) => request('POST', path, body),
  put: (path, body) => request('PUT', path, body),
  patch: (path, body) => request('PATCH', path, body),
  delete: (path) => request('DELETE', path),
}
