// Wireframe conformance (Sprint 2 Day 8): every screen of reference/Wireframes_text.txt that the app has, opened in a real
// browser at laptop (1280), tablet (768) and mobile (360), on the SEEDED stack (`npm run e2e:conformance`).
// Per screen and size it records: words of the wireframe that are missing from the page, sideways scrolling, tap targets
// under 24 px, and axe (WCAG 2.x A and AA). Results go to e2e/.run/conformance-<size>.json; the table in
// sprint/sprint2/reports/wireframe-conformance.md is written from them. The test fails only when the page cannot be
// opened or when a fixed rule (overflow, target size, axe) is broken, so one defect never hides the rest.
import AxeBuilder from '@axe-core/playwright'
import { expect, test, type APIRequestContext, type Page } from '@playwright/test'
import { appendFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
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
type Role = keyof typeof USERS | 'anon'

interface Screen {
  no: string
  name: string
  role: Role
  path: string | ((d: Data) => string)
  words?: string[] // words of the wireframe that must be on the built page (case ignored)
  before?: (page: Page, d: Data) => Promise<void>
  note?: string // known and accepted difference, written into the table
}
interface Data { classId: number; sessionId: number; todaySessionId: number; studentId: number; invoiceId: number; enrollmentId: number; academyId: number; token: string; otherSessionId: number }

async function login(page: Page, role: Role) {
  await page.context().clearCookies()
  if (role === 'anon') return
  const r = await page.request.post('/api/auth/login', { data: { email: USERS[role], password: PW } })
  expect(r.ok(), 'login ' + role).toBeTruthy()
}
const get = async (req: APIRequestContext, p: string) => (await req.get(p)).json()

const D: Data = { classId: 0, sessionId: 0, todaySessionId: 0, studentId: 0, invoiceId: 0, enrollmentId: 0, academyId: 0, token: '', otherSessionId: 0 }
const iso = (d: Date) => d.toISOString().slice(0, 10)
let month = iso(new Date()).slice(0, 7) + '-15' // replaced in beforeAll by the month of the sheet the prep step marked

const SCREENS: Screen[] = [
  { no: '01', name: 'Login', role: 'anon', path: '/login', words: ['Sign in to continue', 'Email', 'Password', 'Sign In', 'Forgot password?'] },
  { no: '02', name: 'Login, invalid credentials', role: 'anon', path: '/login', words: ['Incorrect email or password'],
    before: async (p) => { await p.getByLabel('Email').fill('wrong@email.com'); await p.getByLabel('Password').fill('x'); await p.getByRole('button', { name: 'Sign In' }).click(); await p.getByText('Incorrect email or password').waitFor() } },
  { no: '03', name: 'Forgot password', role: 'anon', path: '/forgot-password', words: ['Reset your password', 'Email', 'Send Reset Link'] },
  { no: '04', name: 'Reset password (opened from the emailed link, here an expired one)', role: 'anon', path: '/reset-password?token=expired-example', words: ['expire', 'request a new'] },
  { no: '05', name: 'Accept invitation', role: 'anon', path: (d) => `/invite/accept?token=${d.token}`, words: ['invited', 'Create Password', 'Confirm Password', 'Activate Account'] },
  { no: '06', name: 'Invitation link expired', role: 'anon', path: '/invite/accept?token=bad-example-token', words: ['expired or was already used', 'Back to Login'] },
  { no: '07', name: 'Session timeout', role: 'anon', path: '/session-expired', words: ['Your session has expired', 'Email', 'Password', 'Sign In Again'] },
  { no: '08', name: 'Access denied', role: 'anon', path: '/403', words: ['Access denied', "don't have permission", 'Back to'] },
  { no: '09', name: 'Admin dashboard', role: 'admin', path: '/admin/dashboard', words: ['Dashboard', 'Classes', 'Enrollment', 'Reports', 'Notifications', 'Active Classes', 'Enrolled Students', 'Overdue Invoices', 'Recent Activity'] },
  { no: '10', name: 'Dashboard, empty academy', role: 'admin', path: '/admin/dashboard', words: [], note: 'Needs an empty academy: checked in the demo-path run (demo-path.spec.ts), not on the seeded data.' },
  { no: '11', name: 'Notifications dropdown (bell)', role: 'admin', path: '/admin/dashboard', words: ['Mark all as read'], note: 'Not built: there is a Notifications page, no bell with a dropdown.' },
  { no: '11b', name: 'Users and invitations (invite screen)', role: 'admin', path: '/admin/users', words: ['Full Name', 'Email', 'Role', 'Send Invitation', 'Resend'] },
  { no: '12', name: 'Classes list', role: 'admin', path: '/admin/classes', words: ['Classes', 'Add Class', 'Tutor', 'Schedule', 'Status'] },
  { no: '13', name: 'Add class', role: 'admin', path: '/admin/classes/new', words: ['Add Class', 'Subject', 'Save Class', 'Cancel'] },
  { no: '14', name: 'Assign tutor', role: 'admin', path: (d) => `/admin/classes/${d.classId}/edit`, words: ['Tutor', 'Save Class', 'Cancel'] },
  { no: '15', name: 'Build schedule', role: 'admin', path: (d) => `/admin/classes/${d.classId}/schedule`, words: ['Weekly Schedule', 'Add Session', 'Mon'] },
  { no: '16', name: 'Deactivate class', role: 'admin', path: '/admin/classes', words: ['Deactivate'],
    before: async (p) => { await p.getByRole('button', { name: /^Deactivate/ }).first().click(); await p.getByText(/Students stay enrolled/).waitFor() } },
  { no: '17', name: 'Enrollment list', role: 'admin', path: '/admin/enrollment', words: ['Enrollments', 'Enroll', 'Student', 'Class', 'Start Date', 'Status'] },
  { no: '18', name: 'Enroll student', role: 'admin', path: '/admin/enrollment/new', words: ['Enroll Student', 'Student', 'Class', 'Start Date', 'End Date', 'Save Enrollment', 'Cancel'] },
  { no: '19', name: 'Transfer student', role: 'admin', path: (d) => `/admin/enrollment/${d.enrollmentId}/transfer`, words: ['Transfer Student', 'Current Enrollment', 'New Class', 'Transfer Date', 'Confirm Transfer', 'Cancel'] },
  { no: '20', name: 'Enroll, mid-term start date', role: 'admin', path: '/admin/enrollment/new', words: ['Start Date'], note: 'Same form as 18; the UC-2 explanatory note is not on the page.' },
  { no: '21', name: 'Student detail / history', role: 'admin', path: (d) => `/admin/enrollment/students/${d.studentId}`, words: ['Attendance', 'Latest Grade', 'Status'] },
  { no: '22', name: 'Fee structures', role: 'admin', path: '/admin/fees', words: ['Fee Structures', 'Invoices', 'Add Fee Structure', 'Amount', 'Billing Cycle'] },
  { no: '23', name: 'Add fee structure', role: 'admin', path: '/admin/fees/new', words: ['Add Fee Structure', 'Amount', 'Billing Cycle', 'Tax Rate', 'Save', 'Cancel'] },
  { no: '24', name: 'Invoices list', role: 'admin', path: '/admin/fees/invoices', words: ['Paid', 'Unpaid', 'Overdue', 'Student', 'Period', 'Amount', 'Status'] },
  { no: '25', name: 'Invoice detail', role: 'admin', path: (d) => `/admin/fees/invoices/${d.invoiceId}`, words: ['Invoice', 'Period', 'Amount', 'Status', 'Payment Attempts', 'Resend Reminder'] },
  { no: '26', name: 'Invoices, overdue filter', role: 'admin', path: '/admin/fees/invoices?status=overdue', words: ['Overdue', 'Resend Reminders to All Overdue'], note: 'No bulk "resend to all" button (wireframe has one).' },
  { no: '27', name: 'Reports, select', role: 'admin', path: '/admin/reports', words: ['Report Type', 'Scope', 'Period', 'Generate Report'] },
  { no: '28', name: 'Attendance report', role: 'admin', path: () => `/admin/reports/attendance?scope=academy&period=monthly&start_date=${month}`, words: ['Attendance Report', 'Export', 'Class', 'Sessions', 'Present', 'Absent'] },
  { no: '29', name: 'Grade trends report', role: 'admin', path: '/admin/reports/grades', words: ['Grade Trends'], note: 'Cut by the Product Owner on Day 5 (attendance and revenue only).' },
  { no: '30', name: 'Revenue report', role: 'admin', path: () => `/admin/reports/revenue?scope=academy&period=monthly&start_date=${month}`, words: ['Revenue Report', 'Export', 'Total Billed', 'Total Collected', 'Outstanding'] },
  { no: '31', name: 'Report, empty result', role: 'admin', path: '/admin/reports/attendance?scope=academy&period=monthly&start_date=2020-01-15', words: ['Attendance Report', 'No data', 'No records found'] },
  { no: '32', name: 'Notification status', role: 'admin', path: '/admin/notifications', words: ['Notification Status', 'Channel', 'Event Type', 'Recipient', 'Status'] },
  { no: '33', name: 'My Schedule, weekly', role: 'tutor', path: '/teacher/dashboard', words: ['My Schedule', 'Attendance', 'Grades', 'This Week'] },
  { no: '34', name: 'Session detail / roster', role: 'tutor', path: (d) => `/teacher/sessions/${d.sessionId}`, words: ['Student', 'Enrollment', 'Status', 'Take Attendance'] },
  { no: '35', name: 'Attendance entry', role: 'tutor', path: (d) => `/teacher/sessions/${d.todaySessionId}/attendance`, words: ['Present', 'Absent', 'Submit Attendance'] },
  { no: '36', name: 'Attendance saved', role: 'tutor', path: (d) => `/teacher/sessions/${d.sessionId}/attendance`, words: ['Attendance Saved', 'Present', 'Absent', 'Back to Schedule'],
    note: 'The "Attendance Saved" panel shows only right after Submit (walked in demo-path.spec.ts); a sheet opened later shows the marks with "already submitted".' },
  { no: '37', name: 'Attendance, access denied', role: 'tutor', path: (d) => `/teacher/sessions/${d.otherSessionId}/attendance`, words: ["not assigned to this class", 'Back to My Schedule'] },
  { no: '38', name: 'Grade entry', role: 'tutor', path: '/teacher/grades', words: ['Student', 'Score', 'Remark', 'Save Grades'],
    before: async (p) => { await p.getByLabel('Class').selectOption({ index: 1 }); await p.getByText('Save Grades').waitFor() } },
  { no: '39', name: 'Grade entry, invalid score', role: 'tutor', path: '/teacher/grades', words: ['between 0 and 100'],
    before: async (p) => { await p.getByLabel('Class').selectOption({ index: 1 }); await p.getByText('Save Grades').waitFor(); await p.getByLabel(/^Score/).first().fill('150'); await p.getByRole('button', { name: 'Save Grades' }).click(); await p.getByText(/between 0 and 100/).first().waitFor() } },
  { no: '40', name: 'Grade history of a student', role: 'tutor', path: (d) => `/teacher/grades/students/${d.studentId}`, words: ['Grade History', 'Term', 'Score', 'Remark', 'Recorded'] },
  { no: '41', name: 'My Schedule, mobile', role: 'tutor', path: '/teacher/dashboard', words: ['This Week', 'My Schedule', 'Attendance', 'Grades'] },
  { no: '42', name: 'Login (student / parent)', role: 'anon', path: '/login', words: ['Sign in to continue', 'Sign In'] },
  { no: '43', name: 'Home, student', role: 'student', path: '/home', words: ['Attendance', 'Latest Grade', 'Next Class', 'Amount Due', 'Home', 'Fees', 'Alerts'] },
  { no: '43b', name: 'Home, parent with child selector', role: 'parent', path: '/home', words: ['Zain', 'Ayesha', 'Attendance', 'Latest Grade', 'Next Class', 'Amount Due', 'Home', 'Fees', 'Alerts'] },
  { no: '44', name: 'Attendance history', role: 'student', path: '/home', words: ['Attendance', 'Date', 'Class', 'Status'] },
  { no: '45', name: 'Grades detail', role: 'student', path: '/home/grades', words: ['Grades', 'Class', 'Term', 'Score'] },
  { no: '46', name: 'Upcoming classes', role: 'student', path: '/home', words: ['Upcoming'] },
  { no: '47', name: 'Ended enrollment', role: 'student', path: '/home', words: ['Enrollment ended'], note: 'Shown only for a student with an ended enrollment; the seed gives that to Hira Noor, not to Zain.' },
  { no: '48', name: 'Invoice list', role: 'student', path: '/home/fees', words: ['Invoices', 'Period', 'Amount', 'Status', 'Pay Now'] },
  { no: '49', name: 'Pay invoice (test mode)', role: 'student', path: (d) => `/home/fees/${d.invoiceId}/pay`, words: ['Pay Invoice', 'Sandbox', 'Card Number', 'Expiry', 'CVC', 'Pay'], note: 'The invoice is the first of the academy; it may belong to another student (then the page says so).' },
  { no: '50', name: 'Payment confirmed', role: 'student', path: '/home/fees', words: ['Payment Confirmed'], note: 'Reached only after paying; walked in demo-path.spec.ts.' },
  { no: '51', name: 'Payment failed', role: 'student', path: '/home/fees', words: ['Payment Failed', 'Try Again'], note: 'Reached only after a declined card; walked in demo-path.spec.ts.' },
  { no: '52', name: 'Alerts history', role: 'student', path: '/home/alerts', words: ['Alerts', 'Sent', 'Home', 'Fees'],
    note: 'Contract 23: label, one sentence, date and "Sent" per alert; the wireframe shows label and status only.' },
  { no: '53', name: 'Alerts, empty', role: 'student', path: '/home/alerts', words: ['NO ALERTS YET', "You're all caught up"],
    before: async (p) => { await p.route('**/api/me/notifications**', (r) => r.fulfill({ json: r.request().url().includes('unread-count') ? { unread: 0 } : { total: 0, unread: 0, notifications: [] } })); await p.reload() },
    note: 'The empty list is served by a route mock in the browser (the seeded student has alerts); the real empty answer is checked in Vitest.' },
  { no: '54', name: 'Platform Admin login', role: 'anon', path: '/login', words: ['Sign in', 'Email', 'Password'], note: 'One login page for every role (the wireframe has /platform/login).' },
  { no: '55', name: 'Academy list', role: 'platform', path: '/platform', words: ['Academies', 'Onboard Academy', 'Status'] },
  { no: '56', name: 'Onboard academy', role: 'platform', path: '/platform/academies/new', words: ['Onboard New Academy', 'Academy Name', 'Currency', 'Tax Rate', 'First Academy Admin', 'Create Academy', 'Cancel'] },
  { no: '57', name: 'Academy detail', role: 'platform', path: (d) => `/platform/academies/${d.academyId}`, words: ['Overview', 'Classes', 'Students', 'Tutors', 'Status'] },
  { no: '58', name: 'Suspend academy', role: 'platform', path: (d) => `/platform/academies/${d.academyId}`, words: ['Suspend'],
    before: async (p) => { await p.getByRole('button', { name: /^Suspend/ }).first().click(); await p.getByText(/lose access/i).first().waitFor() } },
  { no: '59', name: 'Platform users', role: 'platform', path: '/platform/users', words: ['Users', 'Search', 'Role', 'Academy', 'Status'] },
  { no: '60', name: 'Platform user detail', role: 'platform', path: '/platform/users', words: ['Save Changes', 'Deactivate User'], note: 'Needs a user row opened; see the 59 result.' },
  { no: '61', name: 'System health', role: 'platform', path: '/platform/health', words: ['System Health', 'API', 'Database', 'Notification Queue', 'Payment Gateway'] },
  { no: '62', name: 'Audit trail', role: 'platform', path: '/platform/audit', words: ['Audit Trail', 'Academy', 'Action'] },
  { no: '63', name: 'Audit entry detail', role: 'platform', path: '/platform/audit', words: ['Actor', 'Timestamp'], note: 'Needs a row opened; see the 62 result.' },
  { no: '64', name: 'Logout confirmation', role: 'admin', path: '/admin/dashboard', words: ['Log out of Tutomax?', 'You can sign back in', 'Log Out', 'Cancel'],
    before: async (p) => { await p.getByRole('button', { name: 'Sign out' }).click(); await p.getByRole('dialog').waitFor() } },
  { no: '65', name: '404', role: 'anon', path: '/not-found-example', words: ['404', "can't find that page", 'Back to'] },
  { no: '66', name: 'Loading state', role: 'admin', path: '/admin/dashboard', words: ['Loading'], note: 'Too short to catch reliably; seen in code (aria-busy text).' },
]

test.beforeAll(async ({ playwright, baseURL }) => {
  const req = await playwright.request.newContext({ baseURL })
  const as = async (role: keyof typeof USERS) => { await req.post('/api/auth/login', { data: { email: USERS[role], password: PW } }) }
  await as('admin')
  const classes = (await get(req, '/api/admin/classes')).classes
  D.classId = classes.find((c: { name: string }) => c.name === 'Math 101').id
  const students = (await get(req, '/api/admin/students')).students
  D.studentId = students.find((s: { full_name: string }) => s.full_name === 'Zain Malik').id
  const enr = (await get(req, `/api/admin/enrollments?class_id=${D.classId}&student_user_id=${D.studentId}`)).enrollments
  D.enrollmentId = enr[0].id
  const inv = (await get(req, '/api/admin/invoices')).invoices
  D.invoiceId = (inv.find((i: { student: { id: number } }) => i.student.id === D.studentId) ?? inv[0]).id
  await req.post('/api/invitations', { data: { email: 'invitee.example@brightminds.test', full_name: 'Sana Khan Example', role: 'tutor' } })
  const mails = readdirSync(join(RUN, 'outbox')).map((f) => JSON.parse(readFileSync(join(RUN, 'outbox', f), 'utf-8')))
  const m = mails.filter((x) => x.to === 'invitee.example@brightminds.test').pop()
  D.token = /token=([\w\-.]+)/.exec(m.body_text)?.[1] ?? ''
  const acad = await (async () => { await as('platform'); return (await get(req, '/api/platform/academies')).academies })()
  D.academyId = acad[0].id
  await as('tutor')
  const wk = (off: number) => { const d = new Date(); d.setDate(d.getDate() - ((d.getDay() + 6) % 7) + off); return iso(d) }
  const sessions: { id: number; date: string; class_name: string }[] = []
  for (const off of [-7, 0, 7]) sessions.push(...(await get(req, `/api/tutor/schedule?week_start=${wk(off)}`)).sessions)
  const today = iso(new Date())
  D.todaySessionId = (sessions.find((s) => s.date >= today && s.class_name === 'Math 101') ?? sessions[0]).id
  const prep = JSON.parse(readFileSync(join(RUN, 'prep.json'), 'utf-8'))
  D.sessionId = prep.markedSessionId
  month = prep.markedDate.slice(0, 7) + '-15'
  await as('platform')
  await req.dispose()
  const r2 = await playwright.request.newContext({ baseURL })
  // a session of the OTHER tutor of the same academy (wireframe 37: "You're not assigned to this class")
  await r2.post('/api/auth/login', { data: { email: 'imran.qureshi@brightminds.test', password: PW } })
  const other = await get(r2, `/api/tutor/schedule?week_start=${wk(0)}`)
  D.otherSessionId = other.sessions?.[0]?.id ?? 999999
  await r2.dispose()
})

test.describe.configure({ mode: 'serial' })

for (const s of SCREENS) {
  test(`${s.no} ${s.name}`, async ({ page }, info) => {
    const size = info.project.name
    const width = info.project.use.viewport!.width
    mkdirSync(join(RUN, 'shots', size), { recursive: true })
    await login(page, s.role)
    const path = typeof s.path === 'function' ? s.path(D) : s.path
    await page.goto(path)
    await page.waitForLoadState('networkidle').catch(() => undefined)
    if (s.before) await s.before(page, D).catch(() => undefined)
    await page.waitForTimeout(500)
    const text = (await page.locator('body').innerText()).toLowerCase()
    const missing = (s.words ?? []).filter((w) => !text.includes(w.toLowerCase()))
    const m = await page.evaluate(() => {
      const vw = document.documentElement.clientWidth
      const past = [...document.querySelectorAll('body *')].filter((e) => {
        const r = e.getBoundingClientRect()
        return r.right > vw + 1 && r.width > 0 && !e.closest('.overflow-x-auto') && !e.classList.contains('sr-only')
      }).length
      const small = [...document.querySelectorAll('a,button,select,input:not([type=radio]):not([type=checkbox]),textarea')]
        .filter((e) => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && cs.display !== 'inline' && r.height < 24 })
        .map((e) => (e.textContent || (e as HTMLInputElement).name || e.tagName).trim().slice(0, 30))
      return { sw: document.documentElement.scrollWidth, vw, past, small, final: location.pathname + location.search }
    })
    const axe = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze()
    await page.screenshot({ path: join(RUN, 'shots', size, `${s.no}.png`), fullPage: true })
    const row = {
      size, width, no: s.no, name: s.name, role: s.role, path, final: m.final, missing, sideways: m.sw > m.vw + 1 || m.past > 0, scrollWidth: m.sw,
      small: m.small, axe: axe.violations.map((v) => `${v.id} (${v.nodes.length})`), note: s.note ?? '',
      notBuilt: /not built|planned for sprint|coming soon|soon\)/i.test(text) && missing.length > 0,
    }
    appendFileSync(join(RUN, `conformance-${size}.json`), JSON.stringify(row) + '\n')
    expect(row.sideways, `sideways scrolling at ${width}px (scrollWidth ${m.sw})`).toBeFalsy()
    expect.soft(row.small, 'tap targets under 24 px').toEqual([])
    expect.soft(row.axe, 'axe violations').toEqual([])
  })
}

test.afterAll(() => { writeFileSync(join(RUN, 'conformance-done.txt'), new Date().toISOString()) })
