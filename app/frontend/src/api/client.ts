// Thin fetch wrapper. Auth is an HttpOnly cookie set by the backend, so there is
// no token handling here: we only send credentials and react to status codes.

export class ApiError extends Error {
  status: number
  code?: string
  fields?: Record<string, string>
  retryAfter?: number
  attemptsLeft?: number
  /** Per-row problems of a bulk save (contract 15.3 `invalid_score`). */
  rows?: { enrollment_id: number; name: string; message: string }[]
  constructor(status: number, message: string, code?: string, extra: { fields?: Record<string, string>; retryAfter?: number; attemptsLeft?: number; rows?: ApiError['rows'] } = {}) {
    super(message)
    this.status = status
    this.code = code
    this.fields = extra.fields
    this.retryAfter = extra.retryAfter
    this.attemptsLeft = extra.attemptsLeft
    this.rows = extra.rows
  }
}

let onUnauthorized: ((code?: string) => void) | null = null
let onForbidden: (() => void) | null = null
let onPending: (() => void) | null = null
let onBlocked: ((message: string) => void) | null = null

/** AuthProvider registers these so a 401/403 anywhere is handled in one place. */
export function setApiHandlers(h: {
  unauthorized: (code?: string) => void
  forbidden: () => void
  pending: () => void
  blocked: (message: string) => void
}) {
  onUnauthorized = h.unauthorized
  onForbidden = h.forbidden
  onPending = h.pending
  onBlocked = h.blocked
}

/** 403 codes after which the signed-in user cannot use the app at all (contract 2.3, 9.5). */
export const BLOCKED_CODES = ['account_disabled', 'academy_suspended']

/** A request that has not answered completely after this long is given up (a hung server must not spin for ever). */
export const REQUEST_TIMEOUT_MS = 20_000

const UNREACHABLE = "Can't reach the server. Check your connection and try again."
// A change may already have been saved when the answer is late, so the text does not say that nothing happened.
const TIMED_OUT = 'The server took too long to answer. Check your connection, then try again.'
const TOO_MANY = 'Too many requests. Please try again later.'
// The API's "Please check the highlighted fields." makes no sense where no form was sent (a hand-typed address).
const BAD_ADDRESS = 'This page or record is not available. Check the address and try again.'

/** Retry-After header: whole seconds or an HTTP date (RFC 9110). Used when the body has no retry_after_seconds. */
function retryAfterHeader(res: Response): number | undefined {
  const v = res.headers.get('Retry-After')?.trim()
  if (!v) return undefined
  if (/^\d+$/.test(v)) return Number(v)
  const at = Date.parse(v)
  return Number.isNaN(at) ? undefined : Math.max(0, Math.ceil((at - Date.now()) / 1000))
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
  const abort = new AbortController()
  const timer = setTimeout(() => abort.abort(), REQUEST_TIMEOUT_MS)
  const gaveUp = () =>
    abort.signal.aborted ? new ApiError(0, TIMED_OUT, 'timeout') : new ApiError(0, UNREACHABLE, 'network_error')
  let res: Response
  let data: any = null
  try {
    try {
      res = await fetch(`/api${path}`, {
        method: opts.method ?? (opts.body !== undefined ? 'POST' : 'GET'),
        credentials: 'include',
        headers: opts.body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
        body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
        signal: abort.signal,
      })
    } catch {
      throw gaveUp()
    }
    try {
      data = await res.json()
    } catch {
      /* empty or non-JSON body, unless the time ran out while it was still arriving */
      if (abort.signal.aborted) throw gaveUp()
    }
  } finally {
    clearTimeout(timer)
  }
  if (!res.ok) {
    // Contract section 1: { error: { code, message, fields?, retry_after_seconds?, attempts_left? } }
    const e = data?.error ?? {}
    // A 429 without our JSON (a proxy in front of the API) is still a rate limit.
    const code: string | undefined = e.code ?? (res.status === 429 ? 'rate_limited' : undefined)
    let message: string =
      e.message ??
      (res.status === 429
        ? TOO_MANY
        : res.status >= 500
          ? 'Something went wrong on our side. Please try again in a moment.'
          : res.statusText || 'Something went wrong')
    if (res.status === 422 && code === 'validation_error' && opts.body === undefined) message = BAD_ADDRESS
    if (!opts.silent) {
      if (res.status === 401) onUnauthorized?.(code)
      if (res.status === 403 && code === 'forbidden' && !opts.skipForbidden) onForbidden?.()
      // Contract 2.7: not approved yet. skipForbidden does not apply, the waiting page is the only place to be.
      if (res.status === 403 && code === 'account_pending') onPending?.()
      // Deactivated or suspended while signed in. skipForbidden does not apply here either.
      if (res.status === 403 && code && BLOCKED_CODES.includes(code)) onBlocked?.(message)
    }
    throw new ApiError(res.status, message, code, {
      fields: data?.fields ?? e.fields,
      retryAfter: data?.retry_after_seconds ?? e.retry_after_seconds ?? retryAfterHeader(res),
      attemptsLeft: data?.attempts_left ?? e.attempts_left,
      rows: Array.isArray(e.rows) ? e.rows : undefined,
    })
  }
  return data as T
}
