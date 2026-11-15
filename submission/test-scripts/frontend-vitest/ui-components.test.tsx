import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { describe, expect, it } from 'vitest'
import { ConfirmationPanel, SegmentedControl, type SegmentOption } from '../components/ui'
import { a11yViolations } from './helpers'

type Mark = 'present' | 'absent'
const OPTS: SegmentOption<Mark>[] = [
  { value: 'present', label: 'Present', tone: 'success' },
  { value: 'absent', label: 'Absent', tone: 'danger' },
]

function Row({ initial = '' as '' | Mark }) {
  const [v, setV] = useState<'' | Mark>(initial)
  return <SegmentedControl label="Attendance for Zain Malik" value={v} options={OPTS} onChange={setV} />
}

describe('SegmentedControl (shared UI for the attendance sheet, screen 35)', () => {
  it('is a named group of radios, nothing selected until chosen', async () => {
    render(<Row />)
    expect(screen.getByRole('group', { name: 'Attendance for Zain Malik' })).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: 'Present' })).not.toBeChecked()
    await userEvent.setup().click(screen.getByText('Absent'))
    expect(screen.getByRole('radio', { name: 'Absent' })).toBeChecked()
    expect(screen.getByRole('radio', { name: 'Present' })).not.toBeChecked()
  })

  it('works with the keyboard: Tab into the group, arrow key changes the choice', async () => {
    render(<Row initial="present" />)
    const user = userEvent.setup()
    await user.tab()
    expect(screen.getByRole('radio', { name: 'Present' })).toHaveFocus()
    await user.keyboard('{ArrowRight}')
    expect(screen.getByRole('radio', { name: 'Absent' })).toBeChecked()
  })

  it('does not change when disabled and has no axe violations', async () => {
    render(
      <main>
      <SegmentedControl
        label="Attendance for A"
        value="present"
        options={OPTS}
        onChange={() => {
          throw new Error('should not fire')
        }}
        disabled
      />
      </main>,
    )
    await userEvent.setup().click(screen.getByText('Absent'))
    expect(screen.getByRole('radio', { name: 'Present' })).toBeChecked()
    expect(await a11yViolations()).toEqual([])
  })
})

describe('ConfirmationPanel (screen 36)', () => {
  it('announces the result, shows the counts and takes focus', async () => {
    render(
      <main>
      <ConfirmationPanel
        title="Attendance Saved"
        message="Saved to term history"
        stats={[
          { label: 'Present', value: 4 },
          { label: 'Absent', value: 1 },
        ]}
      >
        <a href="/teacher/dashboard">Back to Schedule</a>
      </ConfirmationPanel>
      </main>,
    )
    expect(screen.getByRole('status')).toHaveTextContent('Attendance Saved')
    expect(screen.getByText('Saved to term history')).toBeInTheDocument()
    expect(screen.getByText('Present').nextSibling).toHaveTextContent('4')
    expect(screen.getByText('Absent').nextSibling).toHaveTextContent('1')
    expect(screen.getByRole('link', { name: 'Back to Schedule' })).toBeInTheDocument()
    expect((document.activeElement as HTMLElement).tabIndex).toBe(-1)
    expect(await a11yViolations()).toEqual([])
  })
})
