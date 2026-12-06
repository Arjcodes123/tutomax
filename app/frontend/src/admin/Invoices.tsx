import { useCallback, useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ApiError } from '../api/client'
import { Alert, Button, Spinner } from '../components/ui'
import { usePageTitle } from '../lib/a11y'
import { niceDate } from './enrollmentApi'
import { FeesTabs } from './Fees'
import { feesApi, money, STATUS_LABEL, type Invoice, type InvoiceDetail, type InvoiceList, type InvoiceStatus } from './feesApi'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')

const STATUSES: InvoiceStatus[] = ['paid', 'unpaid', 'overdue']
const isStatus = (v: string | null): v is InvoiceStatus => v !== null && (STATUSES as string[]).includes(v)

const TONE: Record<InvoiceStatus, string> = {
  paid: 'bg-success-bg text-success',
  unpaid: 'bg-canvas text-ink',
  overdue: 'bg-danger-bg text-danger',
}

/** Status is always a word; the colour only helps. */
function StatusWord({ status }: { status: InvoiceStatus }) {
  return <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${TONE[status]}`}>{STATUS_LABEL[status]}</span>
}

const RESULT_LABEL = { pending: 'Not finished', succeeded: 'Succeeded', failed: 'Failed' }

const periodText = (i: Invoice) => `${niceDate(i.period_start)} to ${niceDate(i.period_end)}`

/** Screens 24 and 26 (the filter): /admin/fees/invoices[?status=paid|unpaid|overdue]. */
export function InvoiceListPage() {
  usePageTitle('Invoices & Payments')
  const [params] = useSearchParams()
  const raw = params.get('status')
  const status = isStatus(raw) ? raw : undefined
  const [data, setData] = useState<InvoiceList | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [bulkBusy, setBulkBusy] = useState(false)
  const [bulkNote, setBulkNote] = useState<{ tone: 'success' | 'error'; text: string } | null>(null)

  const load = useCallback(() => {
    setError(null)
    setData(null)
    setBulkNote(null)
    feesApi.invoices(status).then(setData, (e) => setError(messageOf(e)))
  }, [status])
  useEffect(load, [load])

  /** Screen 26: one reminder per overdue invoice, through the same route as the single button (FR-6.2). */
  async function remindAll() {
    if (!data) return
    setBulkBusy(true)
    setBulkNote(null)
    let sent = 0
    let failed = 0
    let paid = 0
    for (const i of data.invoices) {
      try {
        const r = await feesApi.remind(i.id)
        if (r.email_sent) sent += 1
        else failed += 1
      } catch (e) {
        if (e instanceof ApiError && e.code === 'invoice_paid') paid += 1
        else failed += 1
      }
    }
    const total = data.invoices.length
    const extra = `${paid ? ` ${paid} had been paid meanwhile.` : ''}${failed ? ` ${failed} could not be sent; press the button again to retry.` : ''}`
    setBulkNote({
      tone: failed ? 'error' : 'success',
      text: `Reminder resent: ${sent} of ${total} overdue invoice${total === 1 ? '' : 's'}.${extra}`,
    })
    setBulkBusy(false)
  }

  const tab = (on: boolean) =>
    `tap-link inline-flex items-center gap-1 rounded-lg border px-3 py-1.5 text-sm font-medium ${on ? 'border-brand-600 bg-brand-50 text-brand-700' : 'border-line bg-surface text-ink'}`

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Invoices &amp; Payments</h1>
      <FeesTabs current="invoices" />
      <nav aria-label="Filter invoices by status" className="flex flex-wrap gap-2">
        <Link to="/admin/fees/invoices" aria-current={!status ? 'page' : undefined} className={tab(!status)}>
          All
        </Link>
        {STATUSES.map((s) => (
          <Link key={s} to={`/admin/fees/invoices?status=${s}`} aria-current={status === s ? 'page' : undefined} className={tab(status === s)}>
            {STATUS_LABEL[s]}
            {data && <span className="font-semibold">({data.counts[s]})</span>}
          </Link>
        ))}
      </nav>
      {status === 'overdue' && data && data.invoices.length > 0 && (
        <Button variant="secondary" className="w-full sm:w-auto" loading={bulkBusy} onClick={() => void remindAll()}>
          Resend Reminders to All Overdue
        </Button>
      )}
      {bulkNote && <Alert tone={bulkNote.tone}>{bulkNote.text}</Alert>}
      {error && (
        <div className="space-y-3">
          <Alert>{error}</Alert>
          <Button variant="secondary" onClick={load}>
            Try again
          </Button>
        </div>
      )}
      {!error && !data && <Spinner label="Loading invoices..." />}
      {data && data.invoices.length === 0 && (
        <p className="rounded-card border border-dashed border-control bg-surface p-6 text-center text-sm text-muted">
          {status
            ? `No ${STATUS_LABEL[status].toLowerCase()} invoices.`
            : 'No invoices yet. They appear when an active fee structure has been billed to an enrolled student.'}
        </p>
      )}
      {data && data.invoices.length > 0 && (
        <ul aria-label="Invoices" className="grid gap-3 lg:grid-cols-2">
          {data.invoices.map((i) => (
            <li key={i.id} className="space-y-2 rounded-card border border-line bg-surface p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="min-w-0 text-base font-semibold break-words">
                  {i.number} - {i.student.full_name}
                </h2>
                <StatusWord status={i.status} />
              </div>
              <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1 text-sm break-words">
                <dt className="text-muted">For</dt>
                <dd>{i.description}</dd>
                <dt className="text-muted">Period</dt>
                <dd>{periodText(i)}</dd>
                <dt className="text-muted">Amount</dt>
                <dd>{money(i.currency, i.total)}</dd>
                <dt className="text-muted">Due</dt>
                <dd>{niceDate(i.due_date)}</dd>
              </dl>
              <Link to={`/admin/fees/invoices/${i.id}`} aria-label={`Open ${i.number}`} className="tap-link inline-block text-sm text-brand-600 underline">
                Open
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

/** Screen 25: /admin/fees/invoices/:invoiceId, with the reminder button of screen 26 for one invoice. */
export function InvoiceDetailPage() {
  const { invoiceId } = useParams()
  usePageTitle('Invoice')
  const [inv, setInv] = useState<InvoiceDetail | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [missing, setMissing] = useState(false)
  const [busy, setBusy] = useState(false)
  const [note, setNote] = useState<{ tone: 'success' | 'error'; text: string } | null>(null)

  const load = useCallback(() => {
    setError(null)
    // Only digits are an invoice id: anything else is simply not found.
    if (!invoiceId || !/^[1-9]\d{0,8}$/.test(invoiceId)) {
      setMissing(true)
      return
    }
    feesApi.invoice(invoiceId).then(setInv, (e) => {
      if (e instanceof ApiError && e.status === 404) setMissing(true)
      else setError(messageOf(e))
    })
  }, [invoiceId])
  useEffect(load, [load])

  async function remind() {
    if (!inv) return
    setBusy(true)
    setNote(null)
    try {
      const r = await feesApi.remind(inv.id)
      setNote(
        r.email_sent
          ? { tone: 'success', text: `Reminder sent to ${inv.student.full_name}.` }
          : { tone: 'error', text: 'The reminder email could not be sent. Nothing was stored; you can press the button again.' },
      )
    } catch (e) {
      if (e instanceof ApiError && e.code === 'invoice_paid') {
        setNote({ tone: 'error', text: 'This invoice has been paid, so no reminder was sent.' })
        load()
      } else setNote({ tone: 'error', text: messageOf(e) })
    } finally {
      setBusy(false)
    }
  }

  const back = (
    <Link to="/admin/fees/invoices" className="tap-link text-sm text-brand-600 underline">
      Back to invoices
    </Link>
  )
  if (missing)
    return (
      <div className="space-y-3">
        <h1 className="text-xl font-semibold">Invoice not found</h1>
        {back}
      </div>
    )

  return (
    <div className="max-w-2xl space-y-4">
      <h1 className="text-xl font-semibold break-words">{inv ? `Invoice ${inv.number} - ${inv.student.full_name}` : 'Invoice'}</h1>
      {error && (
        <div className="space-y-3">
          <Alert>{error}</Alert>
          <Button variant="secondary" onClick={load}>
            Try again
          </Button>
        </div>
      )}
      {!error && !inv && <Spinner label="Loading invoice..." />}
      {inv && (
        <>
          <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1 text-sm break-words">
            <dt className="text-muted">Status</dt>
            <dd>
              <StatusWord status={inv.status} />
            </dd>
            <dt className="text-muted">Class</dt>
            <dd>{inv.class_name ?? 'Academy-wide fee'}</dd>
            <dt className="text-muted">Period</dt>
            <dd>{periodText(inv)}</dd>
            <dt className="text-muted">Issued</dt>
            <dd>{niceDate(inv.issued_at.slice(0, 10))}</dd>
            <dt className="text-muted">Due</dt>
            <dd>{niceDate(inv.due_date)}</dd>
            {inv.paid_at && (
              <>
                <dt className="text-muted">Paid</dt>
                <dd>{niceDate(inv.paid_at.slice(0, 10))}</dd>
              </>
            )}
          </dl>
          <table className="w-full text-sm">
            <caption className="sr-only">Amounts on invoice {inv.number}</caption>
            <thead>
              <tr className="border-b border-line text-left text-muted">
                <th scope="col" className="py-1.5 pr-3 font-medium">
                  Item
                </th>
                <th scope="col" className="py-1.5 text-right font-medium">
                  Amount
                </th>
              </tr>
            </thead>
            <tbody>
              {inv.lines.map((l, n) => (
                <tr key={n} className="border-b border-line align-top">
                  <td className="py-1.5 pr-3 break-words">{l.description}</td>
                  <td className="py-1.5 text-right whitespace-nowrap">{money(inv.currency, l.amount)}</td>
                </tr>
              ))}
              <tr>
                <td className="py-1.5 pr-3 text-muted">Subtotal</td>
                <td className="py-1.5 text-right whitespace-nowrap">{money(inv.currency, inv.subtotal)}</td>
              </tr>
              <tr>
                <td className="py-1.5 pr-3 text-muted">Tax ({inv.tax_rate} %)</td>
                <td className="py-1.5 text-right whitespace-nowrap">{money(inv.currency, inv.tax_amount)}</td>
              </tr>
              <tr className="font-semibold">
                <td className="py-1.5 pr-3">Total</td>
                <td className="py-1.5 text-right whitespace-nowrap">{money(inv.currency, inv.total)}</td>
              </tr>
            </tbody>
          </table>
          <section aria-labelledby="payments-h" className="space-y-1">
            <h2 id="payments-h" className="text-base font-semibold">
              Payment Attempts
            </h2>
            {inv.payments.length === 0 ? (
              <p className="text-sm text-muted">No payment attempts yet.</p>
            ) : (
              <ul aria-labelledby="payments-h" className="space-y-2">
                {inv.payments.map((p) => (
                  <li key={p.id} className="space-y-1 rounded-card border border-line bg-surface p-3">
                    <p className="text-sm font-semibold">{RESULT_LABEL[p.result] ?? p.result}</p>
                    <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1 text-sm break-words">
                      <dt className="text-muted">Date</dt>
                      <dd>{niceDate(p.date.slice(0, 10))}</dd>
                      <dt className="text-muted">Gateway</dt>
                      <dd>{p.gateway}</dd>
                      <dt className="text-muted">Reference</dt>
                      <dd className="break-all">{p.reference}</dd>
                      <dt className="text-muted">Amount</dt>
                      <dd>{money(p.currency, p.amount)}</dd>
                      {p.failure_message && (
                        <>
                          <dt className="text-muted">Reason</dt>
                          <dd>{p.failure_message}</dd>
                        </>
                      )}
                    </dl>
                  </li>
                ))}
              </ul>
            )}
          </section>
          {note && <Alert tone={note.tone}>{note.text}</Alert>}
          {inv.status !== 'paid' && (
            <Button variant="secondary" className="w-full sm:w-auto" loading={busy} onClick={() => void remind()}>
              Resend Reminder
            </Button>
          )}
          <p>{back}</p>
        </>
      )}
    </div>
  )
}
