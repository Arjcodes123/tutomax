// Tiny mock of the Tutomax API (docs/api-contract.md v0.1), zero dependencies.
// Used to test the auth pages before the real endpoints exist:
//   node mocks/mock-api.mjs            (listens on :8001)
//   API_TARGET=http://localhost:8001 npm run dev
// Magic values: password "Wrong1234" is always rejected; email "locked@x.test" -> 429; "unverified@x.test" -> email_not_verified;
// tokens: "good-invite", "good-reset" work; anything else is 410. OTP code 123456 is correct, 000000 is expired, others invalid.
import http from 'node:http'

const PORT = Number(process.env.MOCK_PORT ?? 8001)
const tutor = {
  id: 7, email: 'tutor@horizon.test', full_name: 'Sana Khan', role: 'tutor', academy_id: 1,
  academy_name: 'Horizon Tutoring Academy', email_verified: true, idle_timeout_minutes: 30,
}
let session = false
let expireNext = false
let otpAttempts = 5

function send(res, status, body, headers = {}) {
  res.writeHead(status, { 'Content-Type': 'application/json', ...headers })
  res.end(body === undefined ? '' : JSON.stringify(body))
}
const err = (res, status, code, message, extra = {}) => send(res, status, { error: { code, message, ...extra } })

http
  .createServer((req, res) => {
    let raw = ''
    req.on('data', (c) => (raw += c))
    req.on('end', () => {
      let b = {}
      try { b = raw ? JSON.parse(raw) : {} } catch { /* ignore */ }
      const url = new URL(req.url, 'http://x')
      const p = url.pathname
      const m = req.method
      console.log(m, p)

      if (p === '/api/health') return send(res, 200, { status: 'ok' })
      if (p === '/__mock/expire') { expireNext = true; return send(res, 200, { ok: true }) }
      if (p === '/api/auth/me') {
        if (expireNext) { expireNext = false; session = false; return err(res, 401, 'session_expired', 'Your session has expired.') }
        return session ? send(res, 200, tutor) : err(res, 401, 'not_authenticated', 'Please sign in.')
      }
      if (p === '/api/auth/login' && m === 'POST') {
        const email = String(b.email ?? '').toLowerCase()
        if (email === 'locked@x.test') return err(res, 429, 'rate_limited', 'Too many attempts.', { retry_after_seconds: 30 })
        if (email === 'disabled@x.test') return err(res, 403, 'account_disabled', 'This account has been deactivated. Contact your academy.')
        if (email === 'unverified@x.test') return err(res, 403, 'email_not_verified', 'Please verify your email.')
        if (email !== tutor.email || b.password !== 'Passw0rd!')
          return err(res, 401, 'invalid_credentials', 'Incorrect email or password. Please try again.')
        session = true
        return send(res, 200, { user: tutor, redirect_to: '/teacher/dashboard' }, { 'Set-Cookie': 'tutomax_session=mock; HttpOnly; Path=/; SameSite=Lax' })
      }
      if (p === '/api/auth/logout' && m === 'POST') { session = false; return send(res, 204) }

      let mm
      if ((mm = p.match(/^\/api\/invitations\/([^/]+)$/)) && m === 'GET') {
        if (mm[1] !== 'good-invite') return err(res, 410, 'invalid_link', 'This link has expired or was already used.')
        return send(res, 200, { full_name: 'Ayesha Malik', email: 'ayesha@horizon.test', role: 'tutor', academy_name: 'Horizon Tutoring Academy', invited_by_name: 'Sana Khan' })
      }
      if ((mm = p.match(/^\/api\/invitations\/([^/]+)\/accept$/)) && m === 'POST') {
        if (mm[1] !== 'good-invite') return err(res, 410, 'invalid_link', 'This link has expired or was already used.')
        if (!b.password || b.password.length < 8) return err(res, 422, 'validation_error', 'Check the highlighted fields.', { fields: { password: 'Must be at least 8 characters.' } })
        return send(res, 201, { email: 'ayesha@horizon.test', otp_required: true })
      }
      if (p === '/api/otp/verify' && m === 'POST') {
        if (b.code === '000000') return err(res, 410, 'otp_expired', 'This code has expired.')
        if (b.code !== '123456') { otpAttempts = Math.max(0, otpAttempts - 1); return err(res, 422, 'otp_invalid', 'Invalid code.', { attempts_left: otpAttempts }) }
        session = true
        return send(res, 200, { verified: true, user: tutor, redirect_to: '/teacher/dashboard' })
      }
      if (p === '/api/otp/resend' && m === 'POST') return send(res, 202, { resend_available_in_seconds: 60 })
      if (p === '/api/auth/forgot-password' && m === 'POST') return send(res, 202, { message: 'Reset link emailed' })
      if ((mm = p.match(/^\/api\/auth\/reset-password\/([^/]+)$/)) && m === 'GET') {
        return mm[1] === 'good-reset' ? send(res, 200, { valid: true }) : err(res, 410, 'invalid_link', 'This link has expired or was already used.')
      }
      if (p === '/api/auth/reset-password' && m === 'POST') {
        if (b.token !== 'good-reset') return err(res, 410, 'invalid_link', 'This link has expired or was already used.')
        return send(res, 200, { message: 'Password updated' })
      }
      err(res, 404, 'not_found', 'Not found.')
    })
  })
  .listen(PORT, () => console.log(`mock API on :${PORT}`))
