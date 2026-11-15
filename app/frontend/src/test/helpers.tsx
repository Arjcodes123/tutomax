import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { vi } from 'vitest'
import axe from 'axe-core'
import App from '../App'

export interface Reply {
  status?: number
  body?: unknown
}
type Handler = Reply | ((body: any, url: string) => Reply)

/**
 * Stubs fetch with a route table keyed "METHOD /api/path". Anything not listed fails the test loudly.
 * Returns the list of calls so tests can assert what the UI sent.
 */
export function mockApi(routes: Record<string, Handler>) {
  const calls: { key: string; body: any }[] = []
  const fn = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input)
    const method = (init?.method ?? 'GET').toUpperCase()
    const key = `${method} ${url.split('?')[0]}`
    const body = init?.body ? JSON.parse(String(init.body)) : undefined
    calls.push({ key, body })
    const h = routes[key]
    if (!h) throw new Error(`Unexpected request ${key}`)
    const r = typeof h === 'function' ? h(body, url) : h
    const status = r.status ?? 200
    return new Response(status === 204 || r.body === undefined ? null : JSON.stringify(r.body), {
      status,
      headers: { 'Content-Type': 'application/json' },
    })
  })
  vi.stubGlobal('fetch', fn)
  return { calls, fn }
}

export const ERR = (status: number, code: string, message: string, extra: object = {}): Reply => ({
  status,
  body: { error: { code, message, ...extra } },
})

export const NOT_LOGGED_IN = ERR(401, 'not_authenticated', 'Please sign in.')

export const TUTOR = {
  id: 2,
  email: 'sana.rahim@brightminds.test',
  full_name: 'Sana Rahim',
  role: 'tutor',
  academy_id: 1,
  academy_name: 'Bright Minds Academy',
  email_verified: true,
}

export function renderApp(path: string, state?: unknown) {
  const [pathname, query] = path.split('?')
  return render(
    <MemoryRouter initialEntries={[{ pathname, search: query ? `?${query}` : '', state }]}>
      <App />
    </MemoryRouter>,
  )
}

/** Runs axe-core on the rendered document. jsdom cannot compute colour contrast, so that rule is switched off here. */
export async function a11yViolations() {
  const r = await axe.run(document.body, { rules: { 'color-contrast': { enabled: false } } })
  return r.violations.map((v) => `${v.id}: ${v.help} -> ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)
}
