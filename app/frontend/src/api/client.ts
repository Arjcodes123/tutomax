// Thin fetch wrapper. Auth is an HttpOnly cookie set by the backend, so there is
// no token handling here: we only send credentials and react to status codes.

export class ApiError extends Error {
  status: number
  code?: string
  fields?: Record<string, string>
  retryAfter?: number
  attemptsLeft?: number
  constructor(status: number, message: string, code?: string, extra: { fields?: Record<string, string>; retryAfter?: number; attemptsLeft?: number } = {}) {
    super(message)
    this.status = status
    this.code = code
    this.fields = extra.fields
    this.retryAfter = extra.retryAfter
    this.attemptsLeft = extra.attemptsLeft
  }
}

let onUnauthorized: ((code?: string) => void) | null = null
let onForbidden: (() => void) | null = null
let onPending: (() => void) | null = null

/** AuthProvider registers these so a 401/403 anywhere is handled in one place. */
export function setApiHandlers(h: { unauthorized: (code?: string) => void; forbidden: () => void; pending: () => void }) {
  onUnauthorized = h.unauthorized
  onForbidden = h.forbidden
  onPending = h.pending
}

interface Opts {
  method?: string
  body?: unknown
  /** Skip the global 401/403 handlers (e.g. login, where 401 means wrong password). */
  silent?: boolean
  /** Skip only the global 403 handler (screen 08). A 401 still goes to the session handler, so the caller needs no refresh() workaround. */
  skipForbidden?: boolean
}

export async function api<T = unknown>(path: string, opts: Opts = {}): Promise<T> {
  let res: Response
  try {
    res = await fetch(`/api${path}`, {
    method: opts.method ?? (opts.body !== undefined ? 'POST' : 'GET'),
    credentials: 'include',
    headers: opts.body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
    body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
    })
  } catch {
    throw new ApiError(0, "Can't reach the server. Check your connection and try again.", 'network_error')
  }
  let data: any = null
  try {
    data = await res.json()
  } catch {
    /* empty or non-JSON body */
  }
  if (!res.ok) {
    // Contract section 1: { error: { code, message, fields?, retry_after_seconds?, attempts_left? } }
    const e = data?.error ?? {}
    const code: string | undefined = e.code
    const message: string =
      e.message ?? (res.status >= 500 ? 'Something went wrong on our side. Please try again in a moment.' : res.statusText || 'Something went wrong')
    if (!opts.silent) {
      if (res.status === 401) onUnauthorized?.(code)
      if (res.status === 403 && code === 'forbidden' && !opts.skipForbidden) onForbidden?.()
      // Contract 2.7: not approved yet. skipForbidden does not apply, the waiting page is the only place to be.
      if (res.status === 403 && code === 'account_pending') onPending?.()
    }
    throw new ApiError(res.status, message, code, { fields: data?.fields ?? e.fields, retryAfter: data?.retry_after_seconds ?? e.retry_after_seconds, attemptsLeft: data?.attempts_left ?? e.attempts_left })
  }
  return data as T
}
