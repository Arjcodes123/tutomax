import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { ApiError } from '../api/client'
import { Alert, Button } from '../components/ui'
import { enrollmentApi, type StudentRow } from './enrollmentApi'
import { parentLinksApi, type ParentLink, type ParentOption } from './parentLinksApi'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')

type Notice = { tone: 'success' | 'error'; text: string }
const selectClass = 'block w-full rounded-lg border border-control bg-surface px-3 py-2.5 text-sm'

/**
 * Users & Invitations, block "Link a parent to a child" (contract 20.1). It links a parent who already has an account
 * to a student of the same academy, lists every link (made here or by a parent invitation) and removes one.
 */
export function ParentLinks() {
  const [parents, setParents] = useState<ParentOption[]>()
  const [students, setStudents] = useState<StudentRow[]>()
  const [links, setLinks] = useState<ParentLink[]>()
  const [loadError, setLoadError] = useState<string>()
  const [parentId, setParentId] = useState('')
  const [childId, setChildId] = useState('')
  const [fieldError, setFieldError] = useState<{ parent?: string; child?: string }>({})
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState<Notice>()
  const [confirming, setConfirming] = useState<number>()
  const [removing, setRemoving] = useState<number>()
  const noticeRef = useRef<HTMLDivElement>(null)
  const latest = useRef(0)

  const load = useCallback(() => {
    const mine = ++latest.current
    setLoadError(undefined)
    Promise.all([parentLinksApi.parents(), enrollmentApi.students(), parentLinksApi.list()]).then(
      ([p, s, l]) => {
        if (mine !== latest.current) return
        setParents(p.parents)
        setStudents(s.students)
        setLinks(l.links)
      },
      (e: unknown) => mine === latest.current && setLoadError(messageOf(e)),
    )
  }, [])
  useEffect(load, [load])

  useEffect(() => {
    if (notice) noticeRef.current?.focus()
  }, [notice])

  async function submit(e: FormEvent) {
    e.preventDefault()
    setNotice(undefined)
    const found: { parent?: string; child?: string } = {}
    if (!parentId) found.parent = 'Choose a parent.'
    if (!childId) found.child = 'Choose a student.'
    setFieldError(found)
    if (found.parent || found.child) return
    const parent = parents?.find((p) => String(p.id) === parentId)
    const child = students?.find((s) => String(s.id) === childId)
    setBusy(true)
    try {
      await parentLinksApi.create({ parent_user_id: Number(parentId), child_user_id: Number(childId) })
      setNotice({ tone: 'success', text: `${parent?.full_name ?? 'The parent'} is now linked to ${child?.full_name ?? 'the student'}.` })
      setParentId('')
      setChildId('')
    } catch (err) {
      setNotice({ tone: 'error', text: messageOf(err) })
    } finally {
      setBusy(false)
      load()
    }
  }

  async function remove(l: ParentLink) {
    setRemoving(l.id)
    try {
      await parentLinksApi.remove(l.id)
      setNotice({ tone: 'success', text: `${l.parent.full_name} is no longer linked to ${l.child.full_name}.` })
    } catch (err) {
      setNotice({
        tone: 'error',
        text: err instanceof ApiError && err.status === 404 ? 'That link no longer exists.' : messageOf(err),
      })
    } finally {
      setRemoving(undefined)
      setConfirming(undefined)
      load()
    }
  }

  const ready = parents && students && links
  return (
    <section aria-labelledby="links-title" className="space-y-3">
      <h2 id="links-title" className="text-base font-semibold">
        Link a parent to a child{links ? ` (${links.length} linked)` : ''}
      </h2>
      <p className="max-w-lg text-sm text-muted">
        For a parent who already has an account. To bring in a new parent, send a Parent invitation above. A parent sees only the
        children linked here.
      </p>
      {notice && (
        <div ref={noticeRef} tabIndex={-1} className="max-w-lg outline-none [overflow-wrap:anywhere]">
          <Alert tone={notice.tone}>{notice.text}</Alert>
        </div>
      )}
      {loadError && (
        <div className="max-w-lg space-y-2">
          <Alert>{loadError}</Alert>
          <Button variant="secondary" onClick={load}>
            Try again
          </Button>
        </div>
      )}
      {!ready && !loadError && (
        <p role="status" className="text-sm text-muted">
          Loading parents and links...
        </p>
      )}
      {ready && (
        <>
          <form onSubmit={submit} noValidate className="max-w-lg space-y-4 rounded-card border border-line bg-surface p-4">
            {parents.length === 0 ? (
              <p className="text-sm text-muted">No parent has an account yet. Send a Parent invitation first.</p>
            ) : (
              <>
                <div className="space-y-1">
                  <label htmlFor="link-parent" className="block text-sm font-medium text-ink">
                    Parent
                  </label>
                  <select
                    id="link-parent"
                    value={parentId}
                    onChange={(e) => setParentId(e.target.value)}
                    aria-invalid={!!fieldError.parent}
                    className={selectClass}
                  >
                    <option value="">Choose a parent</option>
                    {parents.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.full_name} ({p.email})
                      </option>
                    ))}
                  </select>
                  {fieldError.parent && <p className="text-xs text-danger">{fieldError.parent}</p>}
                </div>
                <div className="space-y-1">
                  <label htmlFor="link-child" className="block text-sm font-medium text-ink">
                    Student (the child)
                  </label>
                  <select
                    id="link-child"
                    value={childId}
                    onChange={(e) => setChildId(e.target.value)}
                    aria-invalid={!!fieldError.child}
                    className={selectClass}
                  >
                    <option value="">Choose a student</option>
                    {students.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.full_name} ({s.email})
                      </option>
                    ))}
                  </select>
                  {fieldError.child && <p className="text-xs text-danger">{fieldError.child}</p>}
                </div>
                <Button type="submit" loading={busy}>
                  Link Parent
                </Button>
              </>
            )}
          </form>
          {links.length === 0 ? (
            <p className="rounded-card border border-dashed border-control bg-surface p-6 text-center text-sm text-muted">
              No parent is linked to a student yet.
            </p>
          ) : (
            <ul className="space-y-3">
              {links.map((l) => (
                <li
                  key={l.id}
                  aria-label={`${l.parent.full_name} and ${l.child.full_name}`}
                  className="space-y-2 rounded-card border border-line bg-surface p-4 text-sm"
                >
                  <div className="space-y-1 break-words">
                    <p className="font-semibold">
                      {l.parent.full_name} <span className="font-normal text-muted">(parent of)</span> {l.child.full_name}
                    </p>
                    <p className="break-all text-xs text-muted">
                      {l.parent.email} / {l.child.email}
                    </p>
                  </div>
                  {confirming === l.id ? (
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm">
                        Remove this link? {l.parent.full_name} will stop seeing {l.child.full_name}.
                      </span>
                      <Button
                        variant="secondary"
                        aria-label={`Confirm remove link ${l.parent.full_name} and ${l.child.full_name}`}
                        loading={removing === l.id}
                        onClick={() => void remove(l)}
                      >
                        Yes, remove
                      </Button>
                      <Button variant="secondary" disabled={removing === l.id} onClick={() => setConfirming(undefined)}>
                        Keep
                      </Button>
                    </div>
                  ) : (
                    <Button
                      variant="secondary"
                      aria-label={`Remove link ${l.parent.full_name} and ${l.child.full_name}`}
                      onClick={() => setConfirming(l.id)}
                    >
                      Remove
                    </Button>
                  )}
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </section>
  )
}
