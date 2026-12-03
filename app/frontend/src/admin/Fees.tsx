import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { ApiError } from '../api/client'
import { Alert, Button, Field, FocusPanel, Spinner } from '../components/ui'
import { useFocusOnErrors, usePageTitle } from '../lib/a11y'
import { classesApi, type AdminClass } from './classesApi'
import { CYCLE_LABEL, feesApi, money, type BillingCycle, type Fee, type FeeList } from './feesApi'

const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : 'Something went wrong. Please try again.')

/** The two parts of the billing area, one row under the page title (screens 22 and 24). */
export function FeesTabs({ current }: { current: 'fees' | 'invoices' }) {
  const cls = (on: boolean) =>
    `tap-link inline-flex rounded-lg px-3 py-1.5 text-sm font-medium ${on ? 'bg-brand-50 text-brand-700' : 'text-muted hover:text-ink'}`
  return (
    <nav aria-label="Fees and invoices" className="flex flex-wrap gap-1">
      <Link to="/admin/fees" aria-current={current === 'fees' ? 'page' : undefined} className={cls(current === 'fees')}>
        Fee Structures
      </Link>
      <Link to="/admin/fees/invoices" aria-current={current === 'invoices' ? 'page' : undefined} className={cls(current === 'invoices')}>
        Invoices &amp; Payments
      </Link>
    </nav>
  )
}

function FeeCard({ fee, currency, onChanged }: { fee: Fee; currency: string; onChanged: (f: Fee) => void }) {
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function deactivate() {
    setBusy(true)
    setError(null)
    try {
      onChanged(await feesApi.deactivate(fee.id))
      setConfirming(false)
    } catch (e) {
      setError(messageOf(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <li className="space-y-2 rounded-card border border-line bg-surface p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="min-w-0 text-base font-semibold break-words">{fee.name}</h2>
        <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${fee.is_active ? 'bg-success-bg text-success' : 'bg-canvas text-muted'}`}>
          {fee.is_active ? 'Active' : 'Deactivated'}
        </span>
      </div>
      <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1 text-sm break-words">
        <dt className="text-muted">Applies to</dt>
        <dd>{fee.class_name ?? 'Academy-wide'}</dd>
        <dt className="text-muted">Amount</dt>
        <dd>{money(currency, fee.amount)}</dd>
        <dt className="text-muted">Billing cycle</dt>
        <dd>{CYCLE_LABEL[fee.billing_cycle]}</dd>
      </dl>
      {error && <Alert>{error}</Alert>}
      {fee.is_active &&
        (confirming ? (
          <FocusPanel className="space-y-3 rounded-lg border border-danger/40 bg-danger-bg p-3">
            <h3 className="text-sm font-semibold break-words">Deactivate {fee.name}?</h3>
            <p className="text-sm">
              No new invoices are issued for it. Invoices already issued stay as they are. A deactivated fee cannot be switched on again; add a new
              fee instead.
            </p>
            <div className="flex flex-wrap gap-2">
              <Button variant="secondary" className="border-danger! text-danger!" loading={busy} onClick={() => void deactivate()}>
                Deactivate Fee
              </Button>
              <Button variant="secondary" disabled={busy} onClick={() => setConfirming(false)}>
                Cancel
              </Button>
            </div>
          </FocusPanel>
        ) : (
          <div className="flex flex-wrap items-center gap-4 text-sm">
            <Link to={`/admin/fees/${fee.id}/edit`} aria-label={`Edit ${fee.name}`} className="tap-link text-brand-600 underline">
              Edit
            </Link>
            <Button variant="link" aria-label={`Deactivate ${fee.name}`} onClick={() => setConfirming(true)}>
              Deactivate
            </Button>
          </div>
        ))}
    </li>
  )
}

/** Screen 22: /admin/fees. */
export function FeeListPage() {
  usePageTitle('Fee Structures')
  const notice = (useLocation().state as { notice?: string } | null)?.notice
  const [data, setData] = useState<FeeList | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [done, setDone] = useState<string | undefined>(notice)

  const load = useCallback(() => {
    setError(null)
    feesApi.list().then(setData, (e) => setError(messageOf(e)))
  }, [])
  useEffect(load, [load])

  function changed(f: Fee) {
    setData((d) => (d ? { ...d, fee_structures: d.fee_structures.map((x) => (x.id === f.id ? f : x)) } : d))
    setDone(`${f.name} is deactivated.`)
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-semibold">Fee Structures</h1>
        <Link to="/admin/fees/new" className="inline-flex rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-brand-700">
          + Add Fee Structure
        </Link>
      </div>
      <FeesTabs current="fees" />
      {done && <Alert tone="success">{done}</Alert>}
      {error && (
        <div className="space-y-3">
          <Alert>{error}</Alert>
          <Button variant="secondary" onClick={load}>
            Try again
          </Button>
        </div>
      )}
      {!error && !data && <Spinner label="Loading fee structures..." />}
      {data && data.fee_structures.length === 0 && (
        <p className="rounded-card border border-dashed border-control bg-surface p-6 text-center text-sm text-muted">
          No fee structures yet. Add the first one; invoices are issued from the active fees.
        </p>
      )}
      {data && data.fee_structures.length > 0 && (
        <ul aria-label="All fee structures" className="space-y-3">
          {data.fee_structures.map((f) => (
            <FeeCard key={f.id} fee={f} currency={data.currency} onChanged={changed} />
          ))}
        </ul>
      )}
    </div>
  )
}

const backLink = (
  <Link to="/admin/fees" className="tap-link text-sm text-brand-600 underline">
    Back to fee structures
  </Link>
)

function FeeForm({ existing, classes, currency, taxRate }: { existing?: Fee; classes: AdminClass[]; currency: string; taxRate: string }) {
  const navigate = useNavigate()
  const [name, setName] = useState(existing?.name ?? '')
  const [applies, setApplies] = useState(existing?.class_id ? String(existing.class_id) : '')
  const [amount, setAmount] = useState(existing?.amount ?? '')
  const [cycle, setCycle] = useState<BillingCycle | ''>(existing?.billing_cycle ?? '')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  useFocusOnErrors(errors)

  // A fee keeps pointing at its class even after that class was deactivated (contract 13.4).
  const options = classes.filter((c) => c.is_active || (existing && c.id === existing.class_id))

  async function submit(ev: FormEvent) {
    ev.preventDefault()
    setError(null)
    const found: Record<string, string> = {}
    if (!name.trim()) found.name = 'Enter a name for the fee.'
    if (!amount.trim()) found.amount = 'Enter the amount.'
    else if (!/^\d{1,9}(\.\d{1,2})?$/.test(amount.trim()) || Number(amount) <= 0)
      found.amount = 'Enter an amount above 0 with at most 2 decimals, for example 4500 or 4500.50.'
    if (!cycle) found.billing_cycle = 'Choose monthly or quarterly.'
    setErrors(found)
    if (Object.keys(found).length) return
    setBusy(true)
    const body = { name: name.trim(), class_id: applies ? Number(applies) : null, amount: amount.trim(), billing_cycle: cycle as BillingCycle }
    try {
      const saved = existing ? await feesApi.update(existing.id, body) : await feesApi.create(body)
      navigate('/admin/fees', { state: { notice: `${saved.name} was saved.` } })
    } catch (e) {
      if (e instanceof ApiError && e.fields) setErrors(e.fields)
      setError(
        e instanceof ApiError && e.status === 404
          ? 'That fee or class is no longer available. Reload the page and try again.'
          : messageOf(e),
      )
      setBusy(false)
    }
  }

  const select = (id: string, label: string, value: string, set: (v: string) => void, err: string | undefined, children: ReactNode) => (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-sm font-medium text-ink">
        {label}
      </label>
      <select
        id={id}
        value={value}
        onChange={(e) => set(e.target.value)}
        aria-invalid={!!err}
        aria-describedby={err ? `${id}-error` : undefined}
        className={`block w-full rounded-lg border bg-surface px-3 py-2.5 text-sm ${err ? 'border-danger' : 'border-control'}`}
      >
        {children}
      </select>
      {err && (
        <p id={`${id}-error`} className="text-xs text-danger">
          {err}
        </p>
      )}
    </div>
  )

  return (
    <form onSubmit={submit} noValidate className="space-y-4">
      {error && <Alert>{error}</Alert>}
      <Field label="Name" maxLength={120} value={name} error={errors.name} onChange={(e) => setName(e.target.value)} />
      {select(
        'fee-applies',
        'Applies To',
        applies,
        setApplies,
        errors.class_id,
        <>
          <option value="">Academy-wide (once per student)</option>
          {options.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name} ({c.code})
            </option>
          ))}
        </>,
      )}
      <Field
        label={`Amount (${currency}, before tax)`}
        inputMode="decimal"
        hint="For example 4500 or 4500.50"
        value={amount}
        error={errors.amount}
        onChange={(e) => setAmount(e.target.value)}
      />
      {select(
        'fee-cycle',
        'Billing Cycle',
        cycle,
        (v) => setCycle(v as BillingCycle | ''),
        errors.billing_cycle,
        <>
          <option value="">Choose a billing cycle</option>
          <option value="monthly">Monthly</option>
          <option value="quarterly">Quarterly</option>
        </>,
      )}
      <div className="space-y-1">
        <p className="text-sm font-medium text-ink">Tax Rate</p>
        <p className="text-sm">{taxRate} % (set for the whole academy, read only here)</p>
      </div>
      <Button type="submit" loading={busy}>
        Save
      </Button>
      <p className="text-center text-sm">
        <Link to="/admin/fees" className="tap-link text-brand-600 underline">
          Cancel
        </Link>
      </p>
    </form>
  )
}

/** Screen 23: /admin/fees/new and /admin/fees/:feeId/edit. There is no GET for one fee, so an edit finds it in the list. */
export function FeeFormPage() {
  const { feeId } = useParams()
  const title = feeId ? 'Edit Fee Structure' : 'Add Fee Structure'
  usePageTitle(title)
  const [data, setData] = useState<{ fees: FeeList; classes: AdminClass[] } | null>(null)
  const [error, setError] = useState<string | null>(null)
  const load = useCallback(() => {
    setError(null)
    Promise.all([feesApi.list(), classesApi.list()]).then(
      ([fees, c]) => setData({ fees, classes: c.classes }),
      (e) => setError(messageOf(e)),
    )
  }, [])
  useEffect(load, [load])

  const existing = feeId && data ? data.fees.fee_structures.find((f) => String(f.id) === feeId) : undefined
  return (
    <div className="max-w-lg space-y-4">
      <h1 className="text-xl font-semibold">{title}</h1>
      {error && (
        <div className="space-y-3">
          <Alert>{error}</Alert>
          <Button variant="secondary" onClick={load}>
            Try again
          </Button>
        </div>
      )}
      {!error && !data && <Spinner label="Loading..." />}
      {data && feeId && !existing && (
        <>
          <p className="text-sm">We could not find that fee structure.</p>
          {backLink}
        </>
      )}
      {data && existing && !existing.is_active && (
        <>
          <p className="text-sm break-words">{existing.name} is deactivated and can no longer be changed. Add a new fee instead.</p>
          {backLink}
        </>
      )}
      {data && (!feeId || (existing && existing.is_active)) && (
        <FeeForm existing={existing} classes={data.classes} currency={data.fees.currency} taxRate={data.fees.tax_rate} />
      )}
    </div>
  )
}
