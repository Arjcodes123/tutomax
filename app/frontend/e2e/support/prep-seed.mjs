// Adds what the plain seed lacks, so every wireframe screen has something to show: a fee, invoices, one taken
// attendance sheet, and the parent-child link. Runs against the private stack through the API (and one SQL insert).
import { spawnSync } from 'node:child_process'
import { writeFileSync } from 'node:fs'

async function again(fn) {
  for (let i = 0; ; i++) {
    try { return await fn() } catch (e) { if (i >= 3) throw e }
  }
}

export async function prepSeed({ api, back, env, run }) {
  const PW = env.TUTOMAX_SEED_PASSWORD
  const login = async (email) => {
    const r = await again(() => fetch(`${api}/api/auth/login`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ email, password: PW }) }))
    if (!r.ok) throw new Error('login ' + email + ' ' + r.status)
    return r.headers.getSetCookie().map((c) => c.split(';')[0]).join('; ')
  }
  const call = async (cookie, method, path, body) => {
    const r = await again(() => fetch(api + path, { method, headers: { 'content-type': 'application/json', cookie }, body: body ? JSON.stringify(body) : undefined }))
    const text = await r.text()
    if (!r.ok) throw new Error(`${method} ${path} ${r.status} ${text.slice(0, 200)}`)
    return text ? JSON.parse(text) : null
  }
  const admin = await login('admin@brightminds.test')
  await call(admin, 'POST', '/api/admin/fee-structures', { name: 'Monthly tuition', class_id: null, amount: '4500.00', billing_cycle: 'monthly' })
  const g = spawnSync('python', ['-m', 'app.billing.generate'], { cwd: back, env, encoding: 'utf-8' })
  if (g.status !== 0) throw new Error('generate: ' + g.stderr)
  const link = spawnSync('python', ['-c', `
import sqlite3, datetime, sys
c = sqlite3.connect(sys.argv[1])
p = c.execute("select id from users where email='farah.malik@brightminds.test'").fetchone()[0]
now = datetime.datetime.utcnow().isoformat(sep=' ')
for n in ('zain.malik', 'ayesha.khan'):
    k = c.execute("select id from users where email=?", (n + '@brightminds.test',)).fetchone()[0]
    c.execute("insert into parent_children (parent_user_id, child_user_id, created_at) values (?,?,?)", (p, k, now))
c.commit()
`, `${run}/db.sqlite`], { encoding: 'utf-8' })
  if (link.status !== 0) throw new Error('link: ' + link.stderr)
  // one taken attendance sheet: the tutor's first session of last week
  const tutor = await login('sana.rahim@brightminds.test')
  const today = new Date().toISOString().slice(0, 10)
  let s
  for (const off of [0, -7, -14]) {
    const mon = new Date()
    mon.setDate(mon.getDate() - ((mon.getDay() + 6) % 7) + off)
    const sched = await call(tutor, 'GET', `/api/tutor/schedule?week_start=${mon.toISOString().slice(0, 10)}`)
    s = sched.sessions.filter((x) => x.class_name === 'Math 101' && x.date <= today).pop()
    if (s) break
  }
  if (!s) throw new Error('no past Math 101 session to mark')
  writeFileSync(`${run}/prep.json`, JSON.stringify({ markedSessionId: s.id, markedDate: s.date }))
  const sheet = await call(tutor, 'GET', `/api/tutor/sessions/${s.id}/attendance`)
  await call(tutor, 'PUT', `/api/tutor/sessions/${s.id}/attendance`, { records: sheet.records.map((r, i) => ({ student_id: r.student_id, status: r.name === 'Zain Malik' || r.name === 'Ayesha Khan' || i === 2 ? 'absent' : 'present' })) })
  // grades for Math 101 in the current term (screens 38, 40, 45), so the grade pages have rows
  const classes = (await call(tutor, 'GET', '/api/tutor/classes')).classes
  const math = classes.find((c) => c.name === 'Math 101')
  const terms = (await call(tutor, 'GET', '/api/terms')).terms
  const term = terms.find((t) => t.is_current) ?? terms[0]
  if (math && term) {
    const g = await call(tutor, 'GET', `/api/tutor/classes/${math.id}/grades?term_id=${term.id}`)
    const marks = [78.5, 91, 64, 85, 72, 88, 59, 95]
    await call(tutor, 'PUT', `/api/tutor/classes/${math.id}/grades`, { term_id: term.id, title: 'Term grade', records: g.students.map((x, i) => ({ enrollment_id: x.enrollment_id, score: marks[i % marks.length], remark: i === 0 ? 'Good work' : '' })) })
  }
  // the notification command, so the student and parent have alerts to list (screen 52): the absence above, fee reminders
  const n = spawnSync('python', ['-m', 'app.notifications.send'], { cwd: back, env, encoding: 'utf-8' })
  if (n.status !== 0 && n.status !== 2) throw new Error('notifications: ' + n.stderr)
}
