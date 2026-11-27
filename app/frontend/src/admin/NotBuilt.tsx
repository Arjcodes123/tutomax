import { usePageTitle } from '../lib/a11y'

/** Honest stand-in for an admin page that has a route but no screen yet. */
export function NotBuilt({ title, about }: { title: string; about: string }) {
  usePageTitle(title)
  return (
    <section className="space-y-2 rounded-card border border-line bg-surface p-6">
      <h1 className="text-xl font-semibold">{title}</h1>
      <p className="inline-block rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700">Not built yet</p>
      <p className="text-sm text-muted">{about} This screen is planned for Sprint 2.</p>
    </section>
  )
}
