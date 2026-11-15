import { forwardRef, useEffect, useId, useRef, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode } from 'react'

export function Button({
  variant = 'primary',
  loading,
  className = '',
  children,
  ...p
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'secondary' | 'link'; loading?: boolean }) {
  const base =
    'inline-flex items-center justify-center rounded-lg px-4 py-2.5 text-sm font-medium transition disabled:opacity-60 disabled:cursor-not-allowed'
  const styles = {
    primary: 'bg-brand-600 text-white hover:bg-brand-700 w-full',
    secondary: 'border border-line bg-surface text-ink hover:bg-canvas',
    link: 'tap-link text-brand-600 hover:underline px-0 py-0',
  }[variant]
  return (
    <button className={`${base} ${styles} ${className}`} {...p} disabled={p.disabled || loading} aria-busy={loading || undefined}>
      {loading ? 'Please wait...' : children}
    </button>
  )
}

interface FieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string
  error?: string
  hint?: string
}

export const Field = forwardRef<HTMLInputElement, FieldProps>(function Field(
  { label, error, hint, id, ...p },
  ref,
) {
  const auto = useId()
  const fid = id ?? auto
  const noteId = error ? `${fid}-error` : hint ? `${fid}-hint` : undefined
  return (
    <div className="space-y-1">
      <label htmlFor={fid} className="block text-sm font-medium text-ink">
        {label}
      </label>
      <input
        ref={ref}
        id={fid}
        aria-invalid={!!error}
        aria-describedby={noteId}
        className={`block w-full rounded-lg border bg-surface px-3 py-2.5 text-sm placeholder:text-muted ${error ? 'border-danger' : 'border-control'}`}
        {...p}
      />
      {hint && !error && (
        <p id={`${fid}-hint`} className="text-xs text-muted">
          {hint}
        </p>
      )}
      {error && (
        <p id={`${fid}-error`} className="text-xs text-danger">
          {error}
        </p>
      )}
    </div>
  )
})

export function Alert({ tone = 'error', children }: { tone?: 'error' | 'success' | 'info'; children: ReactNode }) {
  const t = {
    error: 'border-danger/30 bg-danger-bg text-danger',
    success: 'border-success/30 bg-success-bg text-success',
    info: 'border-line bg-canvas text-muted',
  }[tone]
  return (
    <div role={tone === 'error' ? 'alert' : 'status'} className={`rounded-lg border px-3 py-2 text-sm ${t}`}>
      {children}
    </div>
  )
}

export function Spinner({ label = 'Loading' }: { label?: string }) {
  return (
    <div className="flex min-h-[40vh] items-center justify-center text-sm text-muted" role="status">
      {label}
    </div>
  )
}

/** A panel that replaces a form (invalid link, success). It takes focus on mount so the change is not silent. */
export function FocusPanel({ className = '', children }: { className?: string; children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    ref.current?.focus()
  }, [])
  return (
    <div ref={ref} tabIndex={-1} className={`outline-none ${className}`}>
      {children}
    </div>
  )
}

export interface SegmentOption<V extends string = string> {
  value: V
  label: string
  /** colour when selected; default is the brand colour */
  tone?: 'success' | 'danger' | 'brand'
}

const SEGMENT_ON = {
  success: 'bg-success text-white',
  danger: 'bg-danger text-white',
  brand: 'bg-brand-600 text-white',
}

/**
 * Two or more mutually exclusive choices in one row (e.g. Present / Absent on screen 35).
 * Built on real radio inputs, so the browser gives the keyboard behaviour for free: Tab enters the group,
 * arrow keys move and select. `label` names the group for screen readers, e.g. "Attendance for Zain Malik".
 * The selected segment shows a check mark as well as its colour (not colour alone). Each segment is at least 36px tall.
 * `value` may be '' (nothing chosen yet).
 */
export function SegmentedControl<V extends string>({
  label,
  name,
  value,
  options,
  onChange,
  disabled,
  className = '',
}: {
  label: string
  name?: string
  value: V | ''
  options: SegmentOption<V>[]
  onChange: (v: V) => void
  disabled?: boolean
  className?: string
}) {
  const auto = useId()
  const group = name ?? auto
  return (
    <fieldset disabled={disabled} className={`min-w-0 ${className}`}>
      <legend className="sr-only">{label}</legend>
      <div className="inline-flex overflow-hidden rounded-lg border border-control bg-surface">
        {options.map((o, i) => {
          const on = o.value === value
          return (
            <label
              key={o.value}
              className={`relative inline-flex min-h-9 min-w-[5.5rem] cursor-pointer items-center justify-center gap-1 px-3 text-sm font-medium has-[:focus-visible]:outline has-[:focus-visible]:outline-2 has-[:focus-visible]:-outline-offset-4 has-[:focus-visible]:outline-brand-500 has-[:disabled]:cursor-not-allowed has-[:disabled]:opacity-60 ${
                i > 0 ? 'border-l border-control' : ''
              } ${on ? SEGMENT_ON[o.tone ?? 'brand'] : 'text-ink hover:bg-canvas'}`}
            >
              <input
                type="radio"
                name={group}
                value={o.value}
                checked={on}
                onChange={() => onChange(o.value)}
                className="sr-only"
              />
              {on && <span aria-hidden="true">✓</span>}
              {o.label}
            </label>
          )
        })}
      </div>
    </fieldset>
  )
}

/**
 * "It worked" panel that replaces a form (screen 36 "Attendance Saved"). Takes focus on mount and is announced as a
 * status. `stats` are number tiles (Present 4, Absent 1); `children` is the place for the action link or button.
 */
export function ConfirmationPanel({
  title,
  message,
  stats,
  children,
}: {
  title: string
  message?: string
  stats?: { label: string; value: ReactNode }[]
  children?: ReactNode
}) {
  return (
    <FocusPanel className="space-y-4 rounded-card border border-success/30 bg-success-bg p-5">
      <div role="status" className="space-y-1">
        <h2 className="text-lg font-semibold text-success">
          <span aria-hidden="true">✓ </span>
          {title}
        </h2>
        {message && <p className="text-sm text-success">{message}</p>}
      </div>
      {stats && stats.length > 0 && (
        <dl className="flex flex-wrap gap-3">
          {stats.map((s) => (
            <div key={s.label} className="min-w-[6rem] rounded-lg border border-line bg-surface px-4 py-2 text-center">
              <dt className="text-xs text-muted">{s.label}</dt>
              <dd className="text-2xl font-semibold text-ink">{s.value}</dd>
            </div>
          ))}
        </dl>
      )}
      {children}
    </FocusPanel>
  )
}
