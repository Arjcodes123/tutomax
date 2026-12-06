import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { Alert, Button, Spinner } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import { Dashboard } from '../student/StudentHome'
import { PayerMenu } from '../student/Menu'
import { parentApi, type ChildDashboard, type ParentChild } from './api'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')

function Grades({ rows }: { rows: ChildDashboard['grades'] }) {
  return (
    <section aria-labelledby="grades-title" className="space-y-2">
      <h2 id="grades-title" className="text-base font-semibold">
        Grades
      </h2>
      {rows.length === 0 ? (
        <p className="rounded-card border border-dashed border-control bg-surface p-4 text-sm text-muted">No grades have been recorded yet.</p>
      ) : (
        <div role="region" aria-label="Grades table" tabIndex={0} className="overflow-x-auto rounded-card border border-line bg-surface">
          <table aria-label="Grades of the child" className="w-full text-left text-sm">
            <thead className="border-b border-line text-xs text-muted">
              <tr>
                <th scope="col" className="px-3 py-2 font-medium">Class</th>
                <th scope="col" className="px-3 py-2 font-medium">Term</th>
                <th scope="col" className="px-3 py-2 font-medium">Score</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((g, i) => (
                <tr key={`${g.recorded_at}-${i}`} className="border-b border-line last:border-0">
                  <td className="px-3 py-2 align-top break-words">
                    <span className="font-semibold">{g.class_name}</span>
                    <br />
                    <span className="text-xs text-muted">
                      {g.title}
                      {g.remark ? `. ${g.remark}` : ''}
                    </span>
                  </td>
                  <td className="px-3 py-2 align-top break-words">{g.term_name ?? 'No term'}</td>
                  <td className="px-3 py-2 align-top font-semibold">{g.score}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

/** /home for a parent (S2-17, screen 43): "Hi, name", one button per child, then that child's dashboard. The chosen child is kept in ?child=. */
export function ParentHome() {
  usePageTitle('Home')
  const { user } = useAuth()
  const [params, setParams] = useSearchParams()
  const [children, setChildren] = useState<ParentChild[] | null>(null)
  const [listError, setListError] = useState<string | null>(null)
  const [data, setData] = useState<{ id: number; d: ChildDashboard } | null>(null)
  const [error, setError] = useState<string | null>(null)
  const latest = useRef(0)

  const loadChildren = useCallback(() => {
    setListError(null)
    parentApi.children().then((r) => setChildren(r.children), (e: unknown) => setListError(messageOf(e)))
  }, [])
  useEffect(loadChildren, [loadChildren])

  const wanted = Number(params.get('child'))
  const chosen = children?.find((c) => c.id === wanted) ?? children?.[0] ?? null
  const chosenId = chosen?.id ?? null

  const loadChild = useCallback(() => {
    if (chosenId === null) return
    const mine = ++latest.current
    setError(null)
    setData(null) // never show the previous child's numbers while the next one loads
    parentApi.dashboard(chosenId).then(
      (d) => mine === latest.current && setData({ id: chosenId, d }),
      (e: unknown) => mine === latest.current && setError(messageOf(e)),
    )
  }, [chosenId])
  useEffect(loadChild, [loadChild])

  const first = (user?.full_name ?? '').split(' ')[0]
  return (
    <div className="mx-auto max-w-xl space-y-5">
      <PayerMenu />
      <h1 className="text-xl font-semibold break-words">Hi, {first}</h1>
      {listError && (
        <div className="space-y-3">
          <Alert>{listError}</Alert>
          <p className="text-sm text-muted">
            Your invoices and payments are under <Link to="/home/fees" className="tap-link text-brand-600 underline">Fees</Link>.
          </p>
          <Button variant="secondary" onClick={loadChildren}>
            Try again
          </Button>
        </div>
      )}
      {!listError && !children && <Spinner label="Loading your children..." />}
      {children && children.length === 0 && (
        <p className="rounded-card border border-dashed border-control bg-surface p-4 text-sm text-muted">
          No child is linked to your account yet. Ask your academy.
        </p>
      )}
      {children && children.length > 1 && (
        <div role="group" aria-label="Choose a child" className="flex flex-wrap gap-2">
          {children.map((c) => (
            <button
              key={c.id}
              type="button"
              aria-pressed={c.id === chosen?.id}
              onClick={() => setParams({ child: String(c.id) }, { replace: true })}
              className={`inline-flex min-h-10 items-center rounded-full border px-4 py-2 text-sm font-medium break-words ${
                c.id === chosen?.id ? 'border-brand-600 bg-brand-600 text-white' : 'border-control bg-surface text-ink hover:bg-brand-50'
              }`}
            >
              {c.full_name.split(' ')[0]}
            </button>
          ))}
        </div>
      )}
      {chosen && error && (
        <div className="space-y-3">
          <Alert>{error}</Alert>
          <Button variant="secondary" onClick={loadChild}>
            Try again
          </Button>
        </div>
      )}
      {chosen && !error && !data && <Spinner label={`Loading ${chosen.full_name.split(' ')[0]}...`} />}
      {chosen && data && data.id === chosen.id && (
        <Dashboard
          d={data.d}
          heading={<h2 className="text-lg font-semibold break-words">{data.d.student.full_name}</h2>}
          extra={<Grades rows={data.d.grades} />}
        />
      )}
    </div>
  )
}
