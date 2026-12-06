// Second-person runs and the keyboard walk (Sprint 2 Day 8, round 2), on the SEEDED stack:
//   E2E_SPEC=review-r2.spec.ts npm run e2e:conformance   (the config reads E2E_SPEC)
// Every step is written to e2e/.run/review-<size>.log as "OK" or "FAIL" with the counts it saw, so the written run in the
// worklog is a copy of real output. The test never stops at the first failed step: it records and goes on.
import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'
import { appendFileSync, mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const RUN = process.env.E2E_RUN_DIR ?? join(fileURLToPath(new URL('.', import.meta.url)), '.run')
const PW = 'Tutomax#E2e1'
const USERS = {
  admin: 'admin@brightminds.test',
  tutor: 'sana.rahim@brightminds.test',
  student: 'zain.malik@brightminds.test',
  parent: 'farah.malik@brightminds.test',
  platform: 'platform.admin@tutomax.test',
} as const
type Role = keyof typeof USERS

test.describe.configure({ mode: 'serial' })

let log = ''
function note(line: string) {
  appendFileSync(log, line + '\n')
}
async function step(name: string, fn: () => Promise<string | void>) {
  try {
    const detail = await Promise.race([fn(), new Promise<never>((_, no) => setTimeout(() => no(new Error('step took more than 60 s, given up')), 60_000))])
    note(`OK    ${name}${detail ? ' :: ' + detail : ''}`)
  } catch (e) {
    note(`FAIL  ${name} :: ${String((e as Error).message).split('\n')[0].slice(0, 220)}`)
  }
}
async function login(page: Page, role: Role) {
  await page.context().clearCookies()
  const r = await page.request.post('/api/auth/login', { data: { email: USERS[role], password: PW } })
  expect(r.ok(), 'login ' + role).toBeTruthy()
}
/** Layout facts of the page now open: sideways scrolling, tap targets under 24 px, axe violations. */
async function layout(page: Page) {
  const m = await page.evaluate(() => {
    const vw = document.documentElement.clientWidth
    const past = [...document.querySelectorAll('body *')].filter((e) => {
      const r = e.getBoundingClientRect()
      return r.right > vw + 1 && r.width > 0 && !e.closest('.overflow-x-auto') && !e.classList.contains('sr-only')
    }).length
    const small = [...document.querySelectorAll('a,button,select,input:not([type=radio]):not([type=checkbox]),textarea')]
      .filter((e) => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && cs.display !== 'inline' && r.height < 24 }).length
    return { sw: document.documentElement.scrollWidth, vw, past, small }
  })
  const axe = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
  return `scrollWidth ${m.sw}/${m.vw}, overflowing ${m.past}, small targets ${m.small}, axe ${axe.violations.length}${axe.violations.map((v) => ` [${v.id}: ${v.nodes.slice(0, 2).map((n) => n.target.join(' ')).join(' | ')}]`).join('')}`
}
async function open(page: Page, path: string) {
  await page.goto(path)
  await page.waitForLoadState('networkidle').catch(() => undefined)
  await page.waitForTimeout(400)
}
const count = (page: Page, sel: string) => page.locator(sel).count()

test.beforeAll(async ({}, info) => {
  mkdirSync(RUN, { recursive: true })
})

test('review run', async ({ page }, info) => {
  test.setTimeout(480_000)
  const size = info.project.name
  const width = info.project.use.viewport!.width
  log = join(RUN, `review-${size}.log`)
  note(`## ${size} ${width}px`)
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message.slice(0, 120)))
  page.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(m.text().slice(0, 120)) })

  // ---- A. Javeria: admin Notifications page (S2-19) and the Email preview tab (S2-20 support), and the links in the emails
  await login(page, 'admin')
  await page.request.post('/api/invitations', { data: { email: 'review.invitee@brightminds.test', full_name: 'Review Invitee', role: 'student' } })
  await page.request.post('/api/auth/forgot-password', { data: { email: 'sana.rahim@brightminds.test' } })
  await step('A1 open /admin/notifications (Delivery status tab)', async () => {
    await open(page, '/admin/notifications')
    await expect(page.getByRole('heading', { name: 'Notifications', level: 1 })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Notification Status' })).toBeVisible()
    const rows = await count(page, 'section[aria-label="Delivery status"] li')
    const body = await page.locator('section[aria-label="Delivery status"]').innerText()
    return `rows ${rows}; ` + (await layout(page)) + `; counts text: ${body.replace(/\s+/g, ' ').slice(0, 90)}`
  })
  await step('A2 status filter: choose Failed, then back to All', async () => {
    await page.locator('section[aria-label="Delivery status"] select').first().selectOption('failed')
    await page.waitForTimeout(500)
    const failed = await count(page, 'section[aria-label="Delivery status"] li')
    await page.locator('section[aria-label="Delivery status"] select').first().selectOption('')
    await page.waitForTimeout(500)
    return `failed rows ${failed}, all rows ${await count(page, 'section[aria-label="Delivery status"] li')}`
  })
  await step('A3 open the Email preview tab', async () => {
    await page.getByRole('link', { name: 'Email preview' }).click()
    await expect(page.locator('section[aria-label="Email preview"]')).toBeVisible()
    await page.waitForTimeout(600)
    const n = await count(page, 'section[aria-label="Email preview"] li[aria-label]')
    expect(n).toBeGreaterThan(0)
    return `messages ${n}; ` + (await layout(page))
  })
  let hrefs: string[] = []
  await step('A4 collect the links inside the emails', async () => {
    hrefs = await page.locator('section[aria-label="Email preview"] a[href]').evaluateAll((as) => as.map((a) => (a as HTMLAnchorElement).href))
    hrefs = [...new Set(hrefs)].filter((h) => !h.includes('/admin/notifications'))
    return `${hrefs.length} distinct links: ${hrefs.map((h) => new URL(h).pathname).join(', ')}`
  })
  await step('A5 kind filter in Email preview', async () => {
    const sel = page.locator('section[aria-label="Email preview"] select').first()
    const options = await sel.locator('option').allTextContents()
    return `filter options ${options.length}: ${options.join(' / ').slice(0, 140)}`
  })
  let ok = 0
  for (const h of hrefs.slice(0, 8)) {
    await step(`A6 open email link ${new URL(h).pathname}${new URL(h).search ? '?token=...' : ''} signed out`, async () => {
      await page.context().clearCookies()
      await page.goto(h)
      await page.waitForLoadState('networkidle').catch(() => undefined)
      const text = (await page.locator('body').innerText()).replace(/\s+/g, ' ')
      expect(text.toLowerCase()).not.toContain("can't find that page")
      const heading = await page.getByRole('heading').first().innerText()
      ok++
      return `heading "${heading}"; ` + (await layout(page))
    })
  }
  note(`INFO  email links opened without a 404: ${ok} of ${Math.min(hrefs.length, 8)}`)

  // ---- B. Qurat ul Ain's pages: admin link-parent, student detail, grades
  await login(page, 'admin')
  await step('B1 admin Users page: parent links section', async () => {
    await open(page, '/admin/users')
    await expect(page.getByRole('heading', { name: /link/i }).first()).toBeVisible()
    const rows = await count(page, 'section[aria-labelledby="links-title"] li, section[aria-labelledby="links-title"] tbody tr')
    return `link rows ${rows}; ` + (await layout(page))
  })
  let studentId = 0
  await step('B2 enrollment list opens a student', async () => {
    await open(page, '/admin/enrollment')
    const link = page.locator('a[href*="/admin/enrollment/students/"]').first()
    const href = await link.getAttribute('href')
    studentId = Number(href!.split('/').pop())
    return `student links on page ${await count(page, 'a[href*="/admin/enrollment/students/"]')}, first id ${studentId}`
  })
  await step('B3 student detail page (screen 21)', async () => {
    await open(page, `/admin/enrollment/students/${studentId}`)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    const name = await page.getByRole('heading', { level: 1 }).innerText()
    const enr = await count(page, 'ul[aria-label="Enrollments of this student"] > li')
    const att = await count(page, 'table[aria-label="Attendance history"] tbody tr')
    const inv = await count(page, 'ul[aria-label="Invoices of this student"] > li')
    return `${name}: enrollments ${enr}, attendance rows ${att}, invoices ${inv}; ` + (await layout(page))
  })
  await step('B4 student detail sections nav (keyboard: Tab to a section link, Enter)', async () => {
    const links = page.locator('nav[aria-label="Student sections"] a, nav[aria-label="Student sections"] button')
    const n = await links.count()
    if (n > 1) { await links.nth(1).focus(); await page.keyboard.press('Enter'); await page.waitForTimeout(400) }
    return `section links ${n}; ` + (await layout(page))
  })
  await step('B5 admin grade history and terms', async () => {
    await open(page, '/admin/grades')
    const g = await layout(page)
    const rows = await count(page, 'tbody tr')
    await open(page, '/admin/terms')
    return `grades rows ${rows}; ${g}; terms ${await count(page, 'tbody tr, li')} items; ` + (await layout(page))
  })
  await login(page, 'tutor')
  await step('B6 tutor grades page', async () => {
    await open(page, '/teacher/grades')
    await expect(page.getByRole('heading', { name: 'Grades', level: 1 }).first()).toBeVisible()
    return `student rows ${await count(page, 'ul[aria-label="Students"] > li')}, selects ${await count(page, 'select')}; ` + (await layout(page))
  })
  await step('B7 tutor grade history of a student', async () => {
    const l = page.locator('a[href*="/teacher/grades/students/"]').first()
    if ((await l.count()) === 0) return 'no student link on the page before an assessment is chosen'
    await l.click()
    await page.waitForLoadState('networkidle').catch(() => undefined)
    return page.url().replace(/^.*\/teacher/, '/teacher') + '; ' + (await layout(page))
  })
  await login(page, 'student')
  await step('B8 student My Grades', async () => {
    await open(page, '/home/grades')
    await expect(page.getByRole('heading', { name: 'My Grades' })).toBeVisible()
    return `rows ${await count(page, 'tbody tr')}; ` + (await layout(page))
  })

  // ---- C. Alerts (screens 52, 53) as the student and as the parent
  for (const role of ['student', 'parent'] as const) {
    await login(page, role)
    await step(`C1 ${role}: Alerts page lists alerts`, async () => {
      await open(page, '/home/alerts')
      await expect(page.getByRole('heading', { name: 'Alerts', level: 1 })).toBeVisible()
      const rows = await count(page, 'ul[aria-label="Alerts, newest first"] > li')
      const fresh = await count(page, 'ul[aria-label="Alerts, newest first"] >> text=New')
      const empty = await count(page, 'text=NO ALERTS YET')
      return `rows ${rows}, marked New ${fresh}, empty state shown ${empty}; ` + (await layout(page))
    })
    await step(`C2 ${role}: Mark as read on the first new alert`, async () => {
      const b = page.getByRole('button', { name: /^Mark as read: / })
      const before = await b.count()
      if (before === 0) return 'nothing unread to mark'
      await b.first().click()
      await page.waitForTimeout(700)
      return `unread buttons ${before} -> ${await b.count()}`
    })
    await step(`C3 ${role}: Mark all as read`, async () => {
      const all = page.getByRole('button', { name: 'Mark all as read' })
      if ((await all.count()) === 0) return 'button not shown (nothing unread)'
      await all.click()
      await page.waitForTimeout(700)
      return `button after: ${await all.count()}`
    })
  }

  // ---- D. Keyboard walk: Tab through the main pages of each role, record every stop, check the focus ring
  const WALK: [Role, string][] = [
    ['admin', '/admin/dashboard'], ['admin', '/admin/users'], ['admin', '/admin/notifications?tab=email'], ['admin', '/admin/fees/invoices'],
    ['tutor', '/teacher/dashboard'], ['tutor', '/teacher/grades'],
    ['student', '/home'], ['student', '/home/fees'], ['student', '/home/alerts'],
    ['parent', '/home'], ['platform', '/platform'], ['platform', '/platform/health'],
  ]
  for (const [role, path] of WALK) {
    await login(page, role)
    await step(`D keyboard walk ${role} ${path}`, async () => {
      await open(page, path)
      await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur())
      const stops: string[] = []
      let noRing = 0
      let hidden = 0
      let first = ''
      for (let i = 0; i < 70; i++) {
        await page.keyboard.press('Tab')
        const s = await page.evaluate(() => {
          const e = document.activeElement as HTMLElement | null
          if (!e || e === document.body) return null
          const cs = getComputedStyle(e)
          const r = e.getBoundingClientRect()
          const ring = (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0) || cs.boxShadow !== 'none'
          const label = (e.getAttribute('aria-label') || e.textContent || (e as HTMLInputElement).name || e.tagName).trim().replace(/\s+/g, ' ').slice(0, 28)
          return { label: `${e.tagName.toLowerCase()}:${label}`, ring, visible: r.width > 0 && r.height > 0 }
        })
        if (!s) break
        if (!first) first = s.label
        else if (s.label === first && stops.length > 3) break // wrapped round to the start
        stops.push(s.label)
        if (!s.ring) noRing++
        if (!s.visible) hidden++
      }
      expect.soft(noRing, 'stops without a visible focus ring').toBe(0)
      return `${stops.length} stops, without ring ${noRing}, zero-size ${hidden}; first 6: ${stops.slice(0, 6).join(' > ')}`
    })
  }

  // keyboard-only sign in, sign out with the confirmation (screen 64)
  await page.context().clearCookies()
  await step('D2 keyboard-only sign in', async () => {
    await open(page, '/login')
    await page.getByLabel('Email').focus()
    await page.keyboard.type(USERS.student)
    await page.keyboard.press('Tab')
    await page.keyboard.type(PW)
    await page.keyboard.press('Enter')
    await page.waitForURL((u) => !u.pathname.startsWith('/login'), { timeout: 15000 })
    return 'landed on ' + new URL(page.url()).pathname
  })
  await step('D3 keyboard sign out: Enter on Sign out opens the dialog, focus on Cancel', async () => {
    await page.getByRole('button', { name: 'Sign out' }).focus()
    await page.keyboard.press('Enter')
    await expect(page.getByRole('dialog', { name: 'Log out of Tutomax?' })).toBeVisible()
    await expect(page.getByRole('button', { name: 'Cancel' })).toBeFocused()
    return await layout(page)
  })
  await step('D4 Tab stays inside the dialog (3 presses)', async () => {
    const seen: string[] = []
    for (let i = 0; i < 3; i++) {
      await page.keyboard.press('Tab')
      seen.push(await page.evaluate(() => document.activeElement?.textContent?.trim() ?? ''))
    }
    expect(seen.every((t) => t === 'Cancel' || t === 'Log Out')).toBeTruthy()
    return seen.join(' > ')
  })
  await step('D5 Escape cancels and focus goes back to Sign out', async () => {
    await page.keyboard.press('Escape')
    await expect(page.getByRole('dialog')).toHaveCount(0)
    await expect(page.getByRole('button', { name: 'Sign out' })).toBeFocused()
  })
  await step('D6 Enter, Shift+Tab to Log Out, Enter signs out', async () => {
    await page.keyboard.press('Enter')
    await page.keyboard.press('Shift+Tab')
    await expect(page.getByRole('button', { name: 'Log Out' })).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(page.getByRole('heading', { name: 'Sign in to continue' })).toBeVisible()
  })
  note(`INFO  browser errors in the run: ${errors.length}${errors.length ? ' :: ' + errors.slice(0, 4).join(' | ') : ''}`)
})
