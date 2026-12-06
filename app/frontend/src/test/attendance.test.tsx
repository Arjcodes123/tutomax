import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it } from 'vitest'
import { ERR, TUTOR, a11yViolations, mockApi, renderApp } from './helpers'
import { storeDemoToday } from '../teacher/demo'

const ME = 'GET /api/auth/me'
const GET = 'GET /api/tutor/sessions/7/attendance'
const PUT = 'PUT /api/tutor/sessions/7/attendance'

const sheet = (over: object = {}, statuses: (string | null)[] = [null, null, null]) => ({
  session_id: 7,
  class_name: 'Math 101',
  date: '2026-11-10',
  start_time: '09:00',
  status: 'scheduled',
  class_active: true,
  submitted: statuses.every((s) => s !== null),
  present: statuses.filter((s) => s === 'present').length,
  absent: statuses.filter((s) => s === 'absent').length,
  total: statuses.length,
  records: ['Ayesha Khan', 'Bilal Ahmed', 'Zain Malik'].map((name, i) => ({ student_id: 10 + i, name, status: statuses[i] })),
  ...over,
})

afterEach(() => storeDemoToday(undefined))

describe('Attendance entry (screens 35, 36, 37)', () => {
  it('lists the roster defaulting to Present, supports mark all present, submits and shows the counts', async () => {
    const { calls } = mockApi({
      [ME]: { body: TUTOR },
      [GET]: { body: sheet() },
      [PUT]: (body) => ({
        body: sheet({}, body.records.map((r: { status: string }) => r.status)),
      }),
    })
    renderApp('/teacher/sessions/7/attendance')
    expect(await screen.findByRole('heading', { name: 'Math 101' })).toBeInTheDocument()
    expect(screen.getByText('3 present, 0 absent')).toBeInTheDocument()
    const user = userEvent.setup()
    const bilal = screen.getByRole("group", { name: 'Attendance for Bilal Ahmed' })
    await user.click(within(bilal).getByRole('radio', { name: 'Absent' }))
    expect(screen.getByText('2 present, 1 absent')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Mark all present' }))
    expect(screen.getByText('3 present, 0 absent')).toBeInTheDocument()
    await user.click(within(bilal).getByRole('radio', { name: 'Absent' }))
    await user.click(screen.getByRole('button', { name: 'Submit Attendance' }))

    expect(await screen.findByRole('heading', { name: 'Attendance Saved' })).toBeInTheDocument()
    expect(screen.getByText(/Saved to term history/)).toBeInTheDocument()
    expect(screen.getByText('Present').nextElementSibling).toHaveTextContent('2')
    expect(screen.getByText('Absent').nextElementSibling).toHaveTextContent('1')
    expect(screen.getByRole('link', { name: 'Back to Schedule' })).toHaveAttribute('href', '/teacher/dashboard')
    const put = calls.find((c) => c.key.startsWith('PUT'))
    expect(put?.body.records).toEqual([
      { student_id: 10, status: 'present', was: null },
      { student_id: 11, status: 'absent', was: null },
      { student_id: 12, status: 'present', was: null },
    ])  // `was` = what the page loaded (null: unmarked), so a second window cannot be overwritten silently
    expect(await a11yViolations()).toEqual([])
  })

  it('shows saved marks and says so when the session was already submitted', async () => {
    mockApi({ [ME]: { body: TUTOR }, [GET]: { body: sheet({}, ['present', 'absent', 'present']) } })
    renderApp('/teacher/sessions/7/attendance')
    expect(await screen.findByText(/already submitted/)).toBeInTheDocument()
    expect(screen.getByText('2 present, 1 absent')).toBeInTheDocument()
    const bilal = screen.getByRole("group", { name: 'Attendance for Bilal Ahmed' })
    expect(within(bilal).getByRole('radio', { name: 'Absent' })).toBeChecked()
    expect(await a11yViolations()).toEqual([])
  })

  it('screen 37: another tutor\'s session shows the wireframe text and a way back, not the generic 403 page', async () => {
    mockApi({ [ME]: { body: TUTOR }, [GET]: ERR(403, 'forbidden', 'You do not have access to this page.') })
    renderApp('/teacher/sessions/7/attendance')
    expect(await screen.findByText("You're not assigned to this class.")).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Back to My Schedule' })).toHaveAttribute('href', '/teacher/dashboard')
    expect(screen.queryByRole('heading', { name: 'Access denied' })).toBeNull()
  })

  it('a missing or other-academy session shows a neutral message', async () => {
    mockApi({ [ME]: { body: TUTOR }, [GET]: ERR(404, 'not_found', 'We could not find that session.') })
    renderApp('/teacher/sessions/7/attendance')
    expect(await screen.findByText('This session does not exist or is not available to you.')).toBeInTheDocument()
  })

  it('an API refusal on submit (future session) is shown in an alert and nothing is confirmed', async () => {
    mockApi({
      [ME]: { body: TUTOR },
      [GET]: { body: sheet() },
      [PUT]: ERR(409, 'session_in_future', 'This session has not happened yet.'),
    })
    renderApp('/teacher/sessions/7/attendance')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Submit Attendance' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('This session has not happened yet.')
    expect(screen.queryByRole('heading', { name: 'Attendance Saved' })).toBeNull()
    expect(screen.getByRole('button', { name: 'Submit Attendance' })).toBeEnabled()
  })

  it('a session after the (demo) date says so up front and the sheet cannot be submitted', async () => {
    mockApi({ [ME]: { body: TUTOR }, [GET]: { body: sheet({ date: '2026-11-20' }) } })
    renderApp('/teacher/sessions/7/attendance?today=2026-11-12')
    expect(await screen.findByText(/This session has not happened yet \(/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Submit Attendance' })).toBeDisabled()
  })

  it('a session on the demo date itself is open for marking, with no warning', async () => {
    mockApi({ [ME]: { body: TUTOR }, [GET]: { body: sheet({ date: '2026-11-12' }) } })
    renderApp('/teacher/sessions/7/attendance?today=2026-11-12')
    await screen.findByRole('heading', { name: 'Math 101' })
    expect(screen.queryByText(/has not happened yet/)).toBeNull()
    expect(screen.getByRole('button', { name: 'Submit Attendance' })).toBeEnabled()
  })

  it('a cancelled session cannot be submitted', async () => {
    mockApi({ [ME]: { body: TUTOR }, [GET]: { body: sheet({ status: 'cancelled' }) } })
    renderApp('/teacher/sessions/7/attendance')
    expect(await screen.findByText(/session was cancelled/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Submit Attendance' })).toBeDisabled()
  })

  it('an idle-expired session during submit goes to screen 07', async () => {
    mockApi({
      [ME]: (() => {
        let n = 0
        return () => (n++ === 0 ? { body: TUTOR } : ERR(401, 'session_expired', 'Your session has expired.'))
      })(),
      [GET]: { body: sheet() },
      [PUT]: ERR(401, 'session_expired', 'Your session has expired.'),
    })
    renderApp('/teacher/sessions/7/attendance')
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Submit Attendance' }))
    expect(await screen.findByRole('heading', { name: 'Your session has expired' })).toBeInTheDocument()
  })

  it('passes the demo date (?today=) to the API on submit and shows the demo banner', async () => {
    const urls: string[] = []
    mockApi({
      [ME]: { body: TUTOR },
      [GET]: { body: sheet() },
      [PUT]: (_b, url) => {
        urls.push(url)
        return { body: sheet({}, ['present', 'present', 'present']) }
      },
    })
    renderApp('/teacher/sessions/7/attendance?today=2026-11-10')
    expect(await screen.findByText(/Demo date:/)).toBeInTheDocument()
    const user = userEvent.setup()
    await user.click(await screen.findByRole('button', { name: 'Submit Attendance' }))
    await screen.findByRole('heading', { name: 'Attendance Saved' })
    expect(urls).toEqual(['/api/tutor/sessions/7/attendance?today=2026-11-10'])
  })
})
