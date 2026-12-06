// The demo path, in a real browser, on a database with no seed (`npm run e2e`), at laptop (1280), tablet (768) and
// mobile (360). The stack comes from support/stack.mjs: migrations and the Platform Admin setup command only.
// Each size makes its OWN academy (names and addresses carry the size), so the three runs share one empty database and
// the first one is truly fresh. Steps: Platform Admin onboards an academy; the first admin accepts the invitation;
// a tutor signs up with the academy code and is approved; class, schedule, student invited into the class; the tutor
// takes attendance; fee and invoice; the student pays (declined card, then a good one); the admin sees the revenue.
// On the main pages of every step: no sideways scrolling, tap targets of 24 px or more, no axe violations (WCAG A, AA).
import AxeBuilder from '@axe-core/playwright'
import { expect, test, type Page } from '@playwright/test'
import { spawnSync } from 'node:child_process'
import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = fileURLToPath(new URL('.', import.meta.url))
const RUN = process.env.E2E_RUN_DIR ?? join(HERE, '.run')
const BACK = join(HERE, '..', '..', 'backend')
const PW = 'Tutomax#E2e1'
const OWNER = 'owner@tutomax.test'
const PROFILE = 'https://www.linkedin.com/in/example-hamza-e2e' // a made-up handle, only typed into a form, never opened

const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`

function mails(to: string) {
  return readdirSync(join(RUN, 'outbox'))
    .sort()
    .map((f) => JSON.parse(readFileSync(join(RUN, 'outbox', f), 'utf-8')) as { to: string; kind: string; body_text: string })
    .filter((m) => m.to === to)
}
const lastMail = (to: string, kind?: string) => mails(to).filter((m) => !kind || m.kind === kind).pop()
const codeOf = (to: string) => /\b\d{6}\b/.exec(lastMail(to, 'otp')!.body_text)![0]
const linkOf = (to: string) => /(http:\/\/localhost:\d+\/invite\/accept\?token=[\w\-.]+)/.exec(lastMail(to)!.body_text)![1]

/** The rules of the three sizes, on whatever page is open. */
async function looksRight(page: Page, label: string) {
  await page.waitForLoadState('networkidle').catch(() => undefined)
  const width = page.viewportSize()!.width
  const m = await page.evaluate(() => {
    const vw = document.documentElement.clientWidth
    const past = [...document.querySelectorAll('body *')].filter((e) => {
      const r = e.getBoundingClientRect()
      return r.right > vw + 1 && r.width > 0 && !e.closest('.overflow-x-auto') && !e.classList.contains('sr-only')
    }).length
    const small = [...document.querySelectorAll('a,button,select,input:not([type=radio]):not([type=checkbox]),textarea')]
      .filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && getComputedStyle(e).display !== 'inline' && r.height < 24 })
      .map((e) => (e.textContent || e.tagName).trim().slice(0, 30))
    return { sw: document.documentElement.scrollWidth, vw, past, small }
  })
  expect.soft(m.sw, `${label}: scrollWidth at ${width}px`).toBeLessThanOrEqual(width)
  expect.soft(m.past, `${label}: elements past the right edge`).toBe(0)
  expect.soft(m.small, `${label}: tap targets under 24 px`).toEqual([])
  const axe = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
  expect.soft(axe.violations.map((v) => `${v.id} (${v.nodes.length})`), `${label}: axe`).toEqual([])
}

async function signIn(page: Page, email: string) {
  await page.context().clearCookies()
  await page.goto('/login')
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Password').fill(PW)
  await page.getByRole('button', { name: 'Sign In' }).click()
  await page.waitForURL((u) => !u.pathname.startsWith('/login'))
}
const signOut = async (page: Page) => {
  await page.getByRole('button', { name: 'Sign out' }).click()
  await page.getByRole('button', { name: 'Log Out' }).click()
  await expect(page.getByRole('heading', { name: 'Sign in to continue' })).toBeVisible()
}

/** Opens the emailed invitation, sets the password, types the emailed code. Leaves the browser on the person's home. */
async function accept(page: Page, email: string, tutor = false) {
  await page.context().clearCookies()
  await page.goto(linkOf(email))
  await page.getByLabel('Create Password').fill(PW)
  await page.getByLabel('Confirm Password').fill(PW)
  if (tutor) await page.getByLabel('LinkedIn profile').fill(PROFILE)
  await page.getByRole('button', { name: 'Activate Account' }).click()
  await expect(page).toHaveURL(/verify-otp/)
  await page.getByLabel('Verification code').fill(codeOf(email))
  await page.getByRole('button', { name: /verify|confirm|continue/i }).click()
}

/** Chooses the option whose text contains `text` (the option texts carry extras such as a code or an e-mail address). */
async function chooseContaining(page: Page, selector: string, text: string) {
  const value = await page.locator(`${selector} option`).evaluateAll((os, t) => (os as HTMLOptionElement[]).find((o) => o.text.includes(t as string))?.value, text)
  expect(value, `${selector} has an option with ${text}`).toBeTruthy()
  await page.locator(selector).selectOption(value!)
}

test.describe.configure({ mode: 'serial' })
test.setTimeout(600_000)

test('the demo path from an empty database', async ({ page }, info) => {
  const size = info.project.name
  const academy = `Crescent ${size} Centre`
  const admin = `admin.${size}@example.test`
  const tutor = `hamza.${size}@example.test`
  const student = `bilal.${size}@example.test`
  const today = new Date()
  const todayName = DAYS[today.getDay()]
  const started = new Date(today.getTime() - 14 * 86400_000)

  // 1 Platform Admin onboards the academy
  await signIn(page, OWNER)
  await expect(page).toHaveURL(/\/platform/)
  await looksRight(page, '1 platform list')
  await page.goto('/platform/academies/new')
  await page.getByLabel('Academy Name').fill(academy)
  await page.getByLabel('Currency').fill('PKR')
  await page.getByLabel('Tax Rate').fill('16')
  await page.getByLabel('First Academy Admin - Name').fill('Ayesha Siddiqui')
  await page.getByLabel('First Academy Admin - Email').fill(admin)
  await looksRight(page, '1 onboard form')
  await page.getByRole('button', { name: 'Create Academy' }).click()
  await expect(page.getByText('Academy created')).toBeVisible()
  const code = (await page.getByText(/Academy code/).locator('..').innerText()).match(/\b[A-Z0-9]{8}\b/)?.[0]
  expect(code, 'the academy code is on the page').toBeTruthy()
  await looksRight(page, '1 academy created')
  await signOut(page)

  // 2 first admin
  await accept(page, admin)
  await expect(page).toHaveURL(/\/admin\/dashboard/)
  await expect(page.getByText('Create Your First Class')).toBeVisible() // screen 10, empty academy
  await looksRight(page, '2 admin empty dashboard (screen 10)')
  await page.goto('/admin/join-requests')
  await expect(page.getByText(code!)).toBeVisible()
  await signOut(page)

  // 3 the tutor signs up with the code (typed in small letters with spaces) and waits
  await page.goto('/signup')
  await page.getByLabel('Full name').fill('Hamza Qureshi')
  await page.getByLabel('Email').fill(tutor)
  await page.getByLabel('Password', { exact: true }).fill(PW)
  await page.getByLabel('Confirm password').fill(PW)
  await page.getByLabel('LinkedIn profile').fill(PROFILE)
  await page.getByLabel('Academy code').fill(` ${code!.toLowerCase()} `)
  await looksRight(page, '3 sign-up form')
  await page.getByRole('button', { name: /sign up|create|continue|send/i }).click()
  await expect(page).toHaveURL(/verify-otp/)
  await page.getByLabel('Verification code').fill(codeOf(tutor))
  await page.getByRole('button', { name: /verify|confirm|continue/i }).click()
  await expect(page.getByText('Waiting for approval')).toBeVisible()
  await expect(page.getByText(academy)).toHaveCount(0) // a pending tutor is not told the academy
  await looksRight(page, '3 waiting for approval (screen N3)')
  await page.goto('/teacher/dashboard')
  await expect(page).toHaveURL(/\/pending/)

  // 4 the admin approves
  await signIn(page, admin)
  await expect(page.getByText('Tutor join requests waiting: 1')).toBeVisible()
  await page.goto('/admin/join-requests')
  await expect(page.getByText('Hamza Qureshi')).toBeVisible()
  await looksRight(page, '4 join requests (screen N4)')
  await page.getByRole('button', { name: 'Approve Hamza Qureshi' }).click()
  await expect(page.getByRole('button', { name: 'Approve Hamza Qureshi' })).toHaveCount(0)

  // 5 class with the tutor, a weekly session today, a student invited into the class
  await page.goto('/admin/classes/new')
  await page.getByLabel('Class Name').fill(`Mathematics 9 ${size}`)
  await page.getByLabel('Subject').fill('Mathematics')
  await page.getByLabel('Class Code').fill(`MATH-9-${size.toUpperCase()}`)
  await page.getByLabel('Start Date').fill(iso(started))
  await expect(page.locator('#class-tutor option')).not.toHaveCount(1)
  await chooseContaining(page, '#class-tutor', 'Hamza Qureshi')
  await looksRight(page, '5 class form (screen 13)')
  await page.getByRole('button', { name: 'Save Class' }).click()
  await expect(page).toHaveURL(/\/admin\/classes$/)
  await expect(page.getByRole('heading', { name: `Mathematics 9 ${size}` })).toBeVisible()
  await looksRight(page, '5 class list (screen 12)')
  await page.getByRole('link', { name: `Schedule of Mathematics 9 ${size}` }).click()
  await page.getByRole('button', { name: '+ Add Session' }).click()
  await page.getByLabel('Day (session 1)').selectOption(todayName)
  await page.getByLabel('Start (session 1)').fill('00:05')
  await page.getByLabel('End (session 1)').fill('23:55')
  await looksRight(page, '5 schedule (screen 15)')
  await page.getByRole('button', { name: 'Save Schedule' }).click()
  await expect(page.getByText(/saved|Weekly Schedule/i).first()).toBeVisible()
  await page.waitForTimeout(1500)

  await page.goto('/admin/users')
  await page.getByLabel('Full Name').fill('Bilal Ahmed')
  await page.getByLabel('Email').fill(student)
  await page.locator('#invite-role').selectOption('student')
  await expect.poll(() => page.locator('#invite-class option').count()).toBeGreaterThan(1)
  await chooseContaining(page, '#invite-class', `Mathematics 9 ${size}`)
  await looksRight(page, '5 invitations (screen 11 area)')
  await page.getByRole('button', { name: 'Send Invitation' }).click()
  await expect(page.getByText(student).first()).toBeVisible()
  await signOut(page)
  await accept(page, student)
  await expect(page).toHaveURL(/\/home/)
  await expect(page.getByRole('heading', { name: 'Hi, Bilal' })).toBeVisible()
  await looksRight(page, '5 student home (screen 43)')
  await signOut(page)

  // 6 the tutor takes attendance (screens 33 to 36)
  await signIn(page, tutor)
  await expect(page.getByText(`Mathematics 9 ${size}`).first()).toBeVisible()
  await looksRight(page, '6 my schedule (screen 33/41)')
  await page.getByRole('link', { name: new RegExp(`Mathematics 9 ${size}`) }).first().click()
  await looksRight(page, '6 session detail (screen 34)')
  await page.getByRole('link', { name: /Take Attendance/i }).click()
  await expect(page.getByRole('rowheader', { name: 'Bilal Ahmed' })).toBeVisible()
  await looksRight(page, '6 attendance sheet (screen 35)')
  await page.getByRole('button', { name: 'Submit Attendance' }).click()
  await expect(page.getByText('Attendance Saved')).toBeVisible()
  await looksRight(page, '6 attendance saved (screen 36)')
  await signOut(page)

  // 7 fee, invoice, payment (declined, then paid)
  await signIn(page, admin)
  const fee = await page.request.post('/api/admin/fee-structures', { data: { name: 'Monthly tuition', class_id: null, amount: '4500.00', billing_cycle: 'monthly' } })
  expect(fee.ok()).toBeTruthy()
  await page.goto('/admin/fees')
  await expect(page.getByText('Monthly tuition')).toBeVisible()
  await looksRight(page, '7 fee structures (screen 22)')
  const env = {
    ...process.env,
    TUTOMAX_DATABASE_URL: `sqlite:///${join(RUN, 'db.sqlite').split('\\').join('/')}`,
    TUTOMAX_OUTBOX_DIR: join(RUN, 'outbox'),
    PYTHONDONTWRITEBYTECODE: '1',
  }
  const gen = spawnSync('python', ['-m', 'app.billing.generate'], { cwd: BACK, env, encoding: 'utf-8' })
  expect(gen.status, gen.stderr).toBe(0) // there is no button for this yet: a terminal command, as in the demo notes
  await page.goto('/admin/fees/invoices')
  await expect(page.getByText('Bilal Ahmed').first()).toBeVisible()
  await looksRight(page, '7 invoices (screen 24)')
  await signOut(page)

  await signIn(page, student)
  await expect(page.getByText(/PKR 5220/)).toBeVisible() // 4500 plus 16 percent tax
  await page.goto('/home/fees')
  await looksRight(page, '7 invoice list (screen 48)')
  await page.getByRole('link', { name: /^Pay Now/ }).click()
  const card = async (number: string) => {
    await page.getByLabel('Card Number (Test)').fill(number)
    await page.getByLabel('Expiry').fill('12/30')
    await page.getByLabel('CVC').fill('123')
    await page.getByRole('button', { name: /^Pay / }).click()
  }
  await expect(page.getByRole('heading', { name: 'Pay Invoice' })).toBeVisible()
  await looksRight(page, '7 pay form (screen 49)')
  await card('4000 0000 0000 0002')
  await expect(page.getByRole('heading', { name: 'Payment Failed' })).toBeVisible()
  await looksRight(page, '7 payment failed (screen 51)')
  await page.getByRole('link', { name: 'Try Again' }).or(page.getByRole('button', { name: 'Try Again' })).click()
  await card('4242 4242 4242 4242')
  await expect(page.getByRole('heading', { name: 'Payment Confirmed' })).toBeVisible()
  await looksRight(page, '7 payment confirmed (screen 50)')
  await page.goto('/home')
  await expect(page.getByText('Nothing to pay')).toBeVisible()
  await looksRight(page, '7 student home after paying')
  await signOut(page)

  // 8 the admin sees the payment
  await signIn(page, admin)
  await expect(page.getByText(/Revenue/).first()).toBeVisible()
  await looksRight(page, '8 admin dashboard (screen 09)')
  await page.goto('/admin/fees/invoices?status=paid')
  await expect(page.getByText('Bilal Ahmed').first()).toBeVisible()
  await signOut(page)
})
