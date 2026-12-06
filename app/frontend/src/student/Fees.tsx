// Fee pages for students and parents (S2-15, FR-4.4 to 4.6, 5.3, 5.5, screens 48 to 51), on contract 16.
// Test mode only: the FakeGateway. The card fields ask for a test card and switch the browser's card autofill off.
import { useCallback, useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { Link, Route, Routes, useNavigate, useParams } from 'react-router-dom'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { Alert, Button, Field, FocusPanel, Spinner } from '../components/ui'
import { useFocusOnErrors, usePageTitle } from '../lib/a11y'
import { NotFound } from '../pages/Placeholders'
import { money, niceDate } from './format'
import { PayerMenu } from './Menu'
import { payApi, type InvoiceStatus, type PayerInvoice, type PayerInvoiceDetail, type PayerInvoiceList, type PaymentResult, type PaymentStatus } from './payApi'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')
/** Only digits are an id; anything else typed into the address is simply not found. */
const isId = (v: string | undefined): v is string => !!v && /^[1-9]\d{0,8}$/.test(v)

const STATUS: Record<InvoiceStatus, { label: string; tone: string }> = {
  paid: { label: 'Paid', tone: 'bg-success-bg text-success' },
  unpaid: { label: 'Unpaid', tone: 'bg-canvas text-ink' },
  overdue: { label: 'Overdue', tone: 'bg-danger-bg text-danger' },
}
const RESULT: Record<PaymentStatus, string> = { succeeded: 'Successful', failed: 'Failed', pending: 'Not finished' }

/** Status is always a word; the colour only helps. */
function StatusWord({ status }: { status: InvoiceStatus }) {
  return <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${STATUS[status].tone}`}>{STATUS[status].label}</span>
}

const periodText = (i: PayerInvoice) => `${niceDate(i.period_start)} to ${niceDate(i.period_end)}`
const primaryLink = 'flex w-full items-center justify-center rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-brand-700'
const backToFees = (
  <Link to="/home/fees" className="tap-link text-sm text-brand-600 underline">
    Back to Fees
  </Link>
)

/** Loads one thing for a page. A 404 and an address that is not an id both end as "missing". */
function useLoad<T>(id: string | undefined, fetcher: (id: string) => Promise<T>) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [missing, setMissing] = useState(false)
  const load = useCallback(() => {
    setError(null)
    if (!isId(id)) {
      setMissing(true)
      return
    }
    fetcher(id).then(setData, (e) => {
      if (e instanceof ApiError && e.status === 404) setMissing(true)
      else setError(messageOf(e))
    })
  }, [id, fetcher])
  useEffect(load, [load])
  return { data, error, missing, load }
}

function Failed({ error, retry }: { error: string; retry: () => void }) {
  return (
    <div className="space-y-3">
      <Alert>{error}</Alert>
      <Button variant="secondary" onClick={retry}>
        Try again
      </Button>
    </div>
  )
}

function Missing({ what }: { what: string }) {
  return (
    <div className="space-y-3">
      <h1 className="text-xl font-semibold">{what} not found</h1>
      {backToFees}
    </div>
  )
}

/** Screen 48: /home/fees. */
function InvoiceList() {
  usePageTitle('Invoices')
  const parent = useAuth().user?.role === 'parent'
  const [data, setData] = useState<PayerInvoiceList | null>(null)
  const [error, setError] = useState<string | null>(null)
  const load = useCallback(() => {
    setError(null)
    payApi.invoices().then(setData, (e) => setError(messageOf(e)))
  }, [])
  useEffect(load, [load])

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Invoices</h1>
      {error && <Failed error={error} retry={load} />}
      {!error && !data && <Spinner label="Loading invoices..." />}
      {data && (
        <p className="text-sm">
          Amount owed: <span className="font-semibold">{Number(data.amount_owed) > 0 ? money(data.currency, data.amount_owed) : 'Nothing to pay'}</span>
        </p>
      )}
      {data && data.invoices.length === 0 && (
        <p className="rounded-card border border-dashed border-control bg-surface p-6 text-center text-sm text-muted">
          {parent
            ? "No invoices. If you expected to see your child's invoices, ask the academy to check that your account is linked to your child."
            : 'No invoices yet.'}
        </p>
      )}
      {data && data.invoices.length > 0 && (
        <ul aria-label="Your invoices" className="space-y-3">
          {data.invoices.map((i) => (
            <li key={i.id} className="space-y-2 rounded-card border border-line bg-surface p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="min-w-0 text-base font-semibold break-words">{i.number}</h2>
                <StatusWord status={i.status} />
              </div>
              <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1 text-sm break-words">
                {parent && (
                  <>
                    <dt className="text-muted">Student</dt>
                    <dd>{i.student.full_name}</dd>
                  </>
                )}
                <dt className="text-muted">For</dt>
                <dd>{i.description}</dd>
                <dt className="text-muted">Period</dt>
                <dd>{periodText(i)}</dd>
                <dt className="text-muted">Amount</dt>
                <dd>{money(i.currency, i.total)}</dd>
                <dt className="text-muted">{i.paid_at ? 'Paid on' : 'Due'}</dt>
                <dd>{niceDate(i.paid_at ?? i.due_date)}</dd>
              </dl>
              <div className="flex flex-wrap items-center gap-4">
                <Link to={`/home/fees/${i.id}`} aria-label={`Details of ${i.number}`} className="tap-link text-sm text-brand-600 underline">
                  Details
                </Link>
                {i.payable && (
                  <Link
                    to={`/home/fees/${i.id}/pay`}
                    aria-label={`Pay Now, ${i.number}`}
                    className="inline-flex rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
                  >
                    Pay Now
                  </Link>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

const Line = ({ label, value, strong }: { label: ReactNode; value: string; strong?: boolean }) => (
  <li className={`flex justify-between gap-3 border-b border-line py-1.5 ${strong ? 'font-semibold' : ''}`}>
    <span className="min-w-0 break-words">{label}</span>
    <span className="whitespace-nowrap">{value}</span>
  </li>
)

/** /home/fees/:invoiceId: lines, tax, total and the payment attempts (past invoices stay readable, FR-5.5). */
function InvoicePage() {
  const { invoiceId } = useParams()
  usePageTitle('Invoice')
  const { data: inv, error, missing, load } = useLoad<PayerInvoiceDetail>(invoiceId, payApi.invoice)
  if (missing) return <Missing what="Invoice" />
  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold break-words">{inv ? `Invoice ${inv.number}` : 'Invoice'}</h1>
      {error && <Failed error={error} retry={load} />}
      {!error && !inv && <Spinner label="Loading invoice..." />}
      {inv && (
        <>
          <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1 text-sm break-words">
            <dt className="text-muted">Status</dt>
            <dd>
              <StatusWord status={inv.status} />
            </dd>
            <dt className="text-muted">Student</dt>
            <dd>{inv.student.full_name}</dd>
            <dt className="text-muted">Period</dt>
            <dd>{periodText(inv)}</dd>
            <dt className="text-muted">Due</dt>
            <dd>{niceDate(inv.due_date)}</dd>
            {inv.paid_at && (
              <>
                <dt className="text-muted">Paid on</dt>
                <dd>{niceDate(inv.paid_at)}</dd>
              </>
            )}
          </dl>
          <ul aria-label="Amounts" className="text-sm">
            {inv.lines.map((l, n) => (
              <Line key={n} label={l.description} value={money(inv.currency, l.amount)} />
            ))}
            <Line label="Subtotal" value={money(inv.currency, inv.subtotal)} />
            <Line label={`Tax (${inv.tax_rate} %)`} value={money(inv.currency, inv.tax_amount)} />
            <Line label="Total" value={money(inv.currency, inv.total)} strong />
          </ul>
          <section aria-labelledby="attempts-h" className="space-y-2">
            <h2 id="attempts-h" className="text-base font-semibold">
              Payment attempts
            </h2>
            {inv.payments.length === 0 ? (
              <p className="text-sm text-muted">No payment attempts yet.</p>
            ) : (
              <ul className="space-y-2">
                {inv.payments.map((p) => (
                  <li key={p.id} className="rounded-card border border-line bg-surface p-3 text-sm break-words">
                    <span className="font-semibold">{RESULT[p.status]}</span>, {niceDate(p.created_at)}, {money(p.currency, p.amount)}
                    {p.failure_message && <p className="text-muted">{p.failure_message}</p>}
                  </li>
                ))}
              </ul>
            )}
          </section>
          {inv.payable && (
            <Link to={`/home/fees/${inv.id}/pay`} className={primaryLink}>
              Pay Now
            </Link>
          )}
          <p>{backToFees}</p>
        </>
      )}
    </div>
  )
}

function CardForm({ invoice, onPaidAlready }: { invoice: PayerInvoiceDetail; onPaidAlready: () => void }) {
  const navigate = useNavigate()
  const [number, setNumber] = useState('')
  const [expiry, setExpiry] = useState('')
  const [cvc, setCvc] = useState('')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  // `busy` only disables the button after the next render; two submits in the same instant need a lock that holds at once.
  const sending = useRef(false)
  useFocusOnErrors(errors)

  async function submit(ev: FormEvent) {
    ev.preventDefault()
    if (sending.current) return
    setError(null)
    const found: Record<string, string> = {}
    if (!number.trim()) found.card_number = 'Enter the test card number.'
    if (!expiry.trim()) found.expiry = 'Enter the expiry as MM/YY.'
    if (!cvc.trim()) found.cvc = 'Enter the 3 or 4 digit security code.'
    setErrors(found)
    if (Object.keys(found).length) return
    sending.current = true
    setBusy(true)
    let paymentId: number | null = null
    try {
      // An attempt that is still open comes back again, so pressing Pay twice never makes two.
      const started = await payApi.start(invoice.id)
      if (started.checkout.provider !== 'fake') {
        setError('Online payment through this gateway is not available in this app yet. No charge was made.')
        sending.current = false
        setBusy(false)
        return
      }
      paymentId = started.id
      await payApi.charge(started.checkout.reference, { card_number: number.trim(), expiry: expiry.trim(), cvc: cvc.trim() })
      navigate(`/home/fees/payments/${paymentId}`, { replace: true })
    } catch (e) {
      if (e instanceof ApiError && e.status === 422 && e.fields) {
        setErrors(e.fields)
        setError(e.message)
      } else if (e instanceof ApiError && e.code === 'invoice_paid') {
        onPaidAlready()
        return
      } else if (paymentId !== null && e instanceof ApiError && (e.status === 0 || e.status >= 500 || e.code === 'payment_closed')) {
        // The card was sent but we do not know the answer: the result page asks the server instead of guessing.
        navigate(`/home/fees/payments/${paymentId}`, { replace: true })
        return
      } else setError(messageOf(e))
      sending.current = false
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} noValidate className="space-y-4">
      {error && <Alert>{error}</Alert>}
      <Field
        label="Card Number (Test)"
        name="card_number"
        inputMode="numeric"
        autoComplete="off"
        maxLength={30}
        hint="Test mode: 4242 4242 4242 4242 succeeds, 4000 0000 0000 0002 is declined."
        value={number}
        error={errors.card_number}
        onChange={(e) => setNumber(e.target.value)}
      />
      <div className="grid grid-cols-2 items-start gap-3">
        <Field label="Expiry" name="expiry" placeholder="MM/YY" autoComplete="off" maxLength={7} value={expiry} error={errors.expiry} onChange={(e) => setExpiry(e.target.value)} />
        <Field label="CVC" name="cvc" inputMode="numeric" autoComplete="off" maxLength={4} value={cvc} error={errors.cvc} onChange={(e) => setCvc(e.target.value)} />
      </div>
      <Button type="submit" loading={busy}>
        Pay {money(invoice.currency, invoice.total)}
      </Button>
    </form>
  )
}

/** Screen 49: /home/fees/:invoiceId/pay. Opening the page creates nothing; pressing Pay does. */
function PayPage() {
  const { invoiceId } = useParams()
  usePageTitle('Pay Invoice')
  const { data: inv, error, missing, load } = useLoad<PayerInvoiceDetail>(invoiceId, payApi.invoice)
  const [paidMeanwhile, setPaidMeanwhile] = useState(false)
  if (missing) return <Missing what="Invoice" />
  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Pay Invoice</h1>
      <p className="inline-block rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700">Sandbox - no real charge</p>
      {error && <Failed error={error} retry={load} />}
      {!error && !inv && <Spinner label="Loading invoice..." />}
      {inv && (
        <>
          <p className="text-sm break-words">
            {inv.number} for {inv.student.full_name}: {inv.description}. Total {money(inv.currency, inv.total)}, due {niceDate(inv.due_date)}.
          </p>
          {paidMeanwhile || !inv.payable ? (
            <Alert tone="info">This invoice is already paid. There is nothing to pay.</Alert>
          ) : (
            <CardForm invoice={inv} onPaidAlready={() => setPaidMeanwhile(true)} />
          )}
          <p>{backToFees}</p>
        </>
      )}
    </div>
  )
}

/** Screens 50 and 51: /home/fees/payments/:paymentId. Always what the server says, so a reload shows the same. */
function ResultPage() {
  const { paymentId } = useParams()
  const { data: p, error, missing, load } = useLoad<PaymentResult>(paymentId, payApi.payment)
  const title = !p ? 'Payment' : p.status === 'succeeded' ? 'Payment Confirmed' : p.status === 'failed' ? 'Payment Failed' : 'Payment Not Finished'
  usePageTitle(title)
  if (missing) return <Missing what="Payment" />
  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">{title}</h1>
      {error && <Failed error={error} retry={load} />}
      {!error && !p && <Spinner label="Checking the payment..." />}
      {p && (
        <FocusPanel className="space-y-4">
          {p.status === 'succeeded' && <Alert tone="success">✓ Payment confirmed</Alert>}
          {p.status === 'failed' && <Alert>{p.failure_message ?? 'The payment failed. No charge was made.'}</Alert>}
          {p.status === 'pending' && (
            <>
              <Alert tone="info">We have no result for this payment yet. Check again before you pay a second time.</Alert>
              <Button variant="secondary" onClick={load}>
                Check again
              </Button>
            </>
          )}
          <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1 text-sm break-words">
            <dt className="text-muted">Invoice</dt>
            <dd>{p.invoice_number}</dd>
            <dt className="text-muted">Amount</dt>
            <dd>{money(p.currency, p.amount)}</dd>
            <dt className="text-muted">Invoice Status</dt>
            <dd>
              <StatusWord status={p.invoice_status} />
            </dd>
          </dl>
          {p.status !== 'succeeded' && p.invoice_status !== 'paid' && (
            <Link to={`/home/fees/${p.invoice_id}/pay`} className={primaryLink}>
              {p.status === 'failed' ? 'Try Again' : 'Back to the card form'}
            </Link>
          )}
          <p>{backToFees}</p>
        </FocusPanel>
      )}
    </div>
  )
}

/** Mounted at /home/fees/* for students and parents. */
export function PayerFees() {
  return (
    <div className="mx-auto max-w-xl space-y-5">
      <PayerMenu />
      <Routes>
        <Route index element={<InvoiceList />} />
        <Route path=":invoiceId" element={<InvoicePage />} />
        <Route path=":invoiceId/pay" element={<PayPage />} />
        <Route path="payments/:paymentId" element={<ResultPage />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </div>
  )
}
