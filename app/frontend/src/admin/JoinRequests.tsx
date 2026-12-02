import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError } from '../api/client'
import { Alert, Button, FocusPanel } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import { joinApi, type JoinRequest } from './joinApi'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')

const requestedOn = (iso: string) => {
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
}

type Notice = { tone: 'success' | 'error'; text: string }

function Retry({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="space-y-2">
      <Alert>{message}</Alert>
      <Button variant="secondary" onClick={onRetry}>
        Try again
      </Button>
    </div>
  )
}

/** The academy code tutors sign up with (FR-1.8), with Regenerate behind a confirmation. */
function AcademyCode() {
  const [code, setCode] = useState<string>()
  const [loadError, setLoadError] = useState<string>()
  const [confirming, setConfirming] = useState(false)
  const [returnFocus, setReturnFocus] = useState(false) // back to Regenerate after the panel closes
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState<Notice>()

  const load = useCallback(() => {
    setLoadError(undefined)
    joinApi.code().then(
      (r) => setCode(r.join_code),
      (e: unknown) => {
        setCode(undefined) // never leave a code on screen that may have been replaced
        setLoadError(messageOf(e))
      },
    )
  }, [])
  useEffect(load, [load])

  async function regenerate() {
    setBusy(true)
    setNotice(undefined)
    try {
      const r = await joinApi.regenerate()
      setCode(r.join_code)
      setNotice({ tone: 'success', text: 'New code created. The old code no longer works.' })
    } catch (e) {
      // A late or lost answer may still have changed the code, so ask which one is valid now.
      setNotice({ tone: 'error', text: `${messageOf(e)} Check the code shown here before you share it.` })
      load()
    } finally {
      setBusy(false)
      setConfirming(false)
      setReturnFocus(true)
    }
  }

  return (
    <section aria-labelledby="code-title" className="space-y-3 rounded-card border border-line bg-surface p-4">
      <h2 id="code-title" className="text-base font-semibold">
        Academy code
      </h2>
      <p className="text-sm text-muted">
        Give this code to tutors who should sign up for your academy. You still approve each request.
      </p>
      {notice && <Alert tone={notice.tone}>{notice.text}</Alert>}
      {loadError ? (
        <Retry message={loadError} onRetry={load} />
      ) : !code ? (
        <p role="status" className="text-sm text-muted">
          Loading the code...
        </p>
      ) : (
        <>
          <p data-testid="join-code" className="font-mono text-2xl font-semibold tracking-widest break-all">
            {code}
          </p>
          {confirming ? (
            <FocusPanel className="max-w-lg space-y-3 rounded-lg border border-danger/40 bg-danger-bg p-4">
              <h3 className="text-sm font-semibold">Replace the academy code?</h3>
              <p className="text-sm">
                The current code stops working at once. Requests already made stay in the list.
              </p>
              <div className="flex flex-wrap gap-2">
                <Button variant="secondary" className="border-danger! text-danger!" loading={busy} onClick={() => void regenerate()}>
                  Replace code
                </Button>
                <Button
                  variant="secondary"
                  disabled={busy}
                  onClick={() => {
                    setConfirming(false)
                    setReturnFocus(true)
                  }}
                >
                  Keep this code
                </Button>
              </div>
            </FocusPanel>
          ) : (
            <Button
              variant="secondary"
              autoFocus={returnFocus}
              onClick={() => {
                setNotice(undefined)
                setConfirming(true)
              }}
            >
              Regenerate...
            </Button>
          )}
        </>
      )}
    </section>
  )
}

/** Waiting tutor sign-ups (FR-1.11) with their LinkedIn profile (FR-1.12). Reject asks first. */
function Requests() {
  const [requests, setRequests] = useState<JoinRequest[]>()
  const [loadError, setLoadError] = useState<string>()
  const [notice, setNotice] = useState<Notice>()
  const [busyId, setBusyId] = useState<number>()
  const [rejecting, setRejecting] = useState<number>()
  const [cancelled, setCancelled] = useState<number>()
  const latest = useRef(0)
  const noticeRef = useRef<HTMLDivElement>(null)

  const load = useCallback(() => {
    const mine = ++latest.current // an older answer must not bring back a decided request
    setLoadError(undefined)
    joinApi.list().then(
      (r) => mine === latest.current && setRequests(r.requests),
      (e: unknown) => mine === latest.current && setLoadError(messageOf(e)),
    )
  }, [])
  useEffect(load, [load])
  // The row that was acted on is gone, so focus goes to the result.
  useEffect(() => {
    if (notice) noticeRef.current?.focus()
  }, [notice])

  async function decide(r: JoinRequest, approve: boolean) {
    setBusyId(r.id)
    setNotice(undefined)
    try {
      let result: Notice
      if (approve) {
        const { email_sent } = await joinApi.approve(r.id)
        result = email_sent
          ? { tone: 'success', text: `${r.full_name} is approved. We emailed them that they can sign in.` }
          : {
              tone: 'error',
              text: `${r.full_name} is approved, but the email could not be sent. Tell them they can sign in now (${r.email}).`,
            }
      } else {
        await joinApi.reject(r.id)
        // The reply is empty (204), so nothing is claimed about the email.
        result = { tone: 'success', text: `The request from ${r.full_name} is rejected and the account is deleted.` }
      }
      setRequests((list) => list?.filter((x) => x.id !== r.id))
      setNotice(result)
    } catch (e) {
      setNotice({
        tone: 'error',
        text:
          e instanceof ApiError && e.status === 404
            ? `The request from ${r.full_name} is no longer waiting. It may already have been decided.`
            : messageOf(e),
      })
    } finally {
      setBusyId(undefined)
      setRejecting(undefined)
      load() // the server's list is the truth, also after a failure
    }
  }

  return (
    <section aria-labelledby="requests-title" className="space-y-3">
      <h2 id="requests-title" className="text-base font-semibold">
        Waiting requests{requests ? ` (${requests.length})` : ''}
      </h2>
      {notice && (
        <div ref={noticeRef} tabIndex={-1} className="outline-none">
          <Alert tone={notice.tone}>{notice.text}</Alert>
        </div>
      )}
      {loadError && <Retry message={loadError} onRetry={load} />}
      {!requests ? (
        !loadError && (
          <p role="status" className="text-sm text-muted">
            Loading requests...
          </p>
        )
      ) : requests.length === 0 ? (
        <p className="rounded-card border border-dashed border-control bg-surface p-6 text-center text-sm text-muted">
          No tutor is waiting for approval.
        </p>
      ) : (
        <ul className="space-y-3">
          {requests.map((r) => (
            <li key={r.id} aria-label={r.full_name} className="space-y-2 rounded-card border border-line bg-surface p-4 text-sm">
              <div className="space-y-1 break-words">
                <p className="font-semibold">{r.full_name}</p>
                <p className="break-all text-muted">{r.email}</p>
                <p className="break-all">
                  {/* Only a secure web address becomes a link. */}
                  {r.linkedin_url?.startsWith('https://') ? (
                    <a href={r.linkedin_url} target="_blank" rel="noopener noreferrer" className="tap-link text-brand-600 underline">
                      {r.linkedin_url}
                      <span className="sr-only"> (LinkedIn profile, opens in a new tab)</span>
                    </a>
                  ) : (
                    <span className="text-muted">No LinkedIn profile address</span>
                  )}
                </p>
                <p className="text-xs text-muted">Requested {requestedOn(r.requested_at)}</p>
              </div>
              {rejecting === r.id ? (
                <FocusPanel className="max-w-lg space-y-3 rounded-lg border border-danger/40 bg-danger-bg p-4">
                  <h3 className="font-semibold">Reject {r.full_name}?</h3>
                  <p>The pending account is deleted and they get an email. They can sign up again.</p>
                  <div className="flex flex-wrap gap-2">
                    <Button
                      variant="secondary"
                      className="border-danger! text-danger!"
                      loading={busyId === r.id}
                      onClick={() => void decide(r, false)}
                    >
                      Reject request
                    </Button>
                    <Button
                      variant="secondary"
                      disabled={busyId !== undefined}
                      onClick={() => {
                        setRejecting(undefined)
                        setCancelled(r.id)
                      }}
                    >
                      Cancel
                    </Button>
                  </div>
                </FocusPanel>
              ) : (
                <div className="flex flex-wrap gap-2">
                  <Button
                    className="w-auto!"
                    aria-label={`Approve ${r.full_name}`}
                    loading={busyId === r.id}
                    disabled={busyId !== undefined}
                    onClick={() => void decide(r, true)}
                  >
                    Approve
                  </Button>
                  <Button
                    variant="secondary"
                    aria-label={`Reject ${r.full_name}...`}
                    autoFocus={cancelled === r.id}
                    disabled={busyId !== undefined}
                    onClick={() => {
                      setNotice(undefined)
                      setRejecting(r.id)
                    }}
                  >
                    Reject...
                  </Button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

/** Screen N4, /admin/join-requests (S2-07, contract 11). */
export function JoinRequests() {
  usePageTitle('Join Requests')
  return (
    <div className="space-y-5">
      <h1 className="text-xl font-semibold">Join Requests</h1>
      <Requests />
      <AcademyCode />
    </div>
  )
}
