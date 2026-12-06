import { useEffect, useState } from 'react'

interface InstallEvent extends Event {
  prompt: () => Promise<void>
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>
}

/** Offline notice and the "Install app" button (S2-13). Shown above the page content, nothing when online and not installable. */
export function PwaBar() {
  const [online, setOnline] = useState(typeof navigator === 'undefined' ? true : navigator.onLine)
  const [install, setInstall] = useState<InstallEvent | null>(null)

  useEffect(() => {
    const up = () => setOnline(true)
    const down = () => setOnline(false)
    const ask = (e: Event) => {
      e.preventDefault()
      setInstall(e as InstallEvent)
    }
    const done = () => setInstall(null)
    window.addEventListener('online', up)
    window.addEventListener('offline', down)
    window.addEventListener('beforeinstallprompt', ask)
    window.addEventListener('appinstalled', done)
    return () => {
      window.removeEventListener('online', up)
      window.removeEventListener('offline', down)
      window.removeEventListener('beforeinstallprompt', ask)
      window.removeEventListener('appinstalled', done)
    }
  }, [])

  async function installNow() {
    if (!install) return
    await install.prompt()
    await install.userChoice
    setInstall(null)
  }

  if (online && !install) return null
  return (
    <div className="mb-4 space-y-2">
      {!online && (
        <p role="status" className="rounded-lg border border-line bg-surface px-3 py-2 text-sm text-ink">
          You are offline. Pages you already opened may show old data, and nothing can be saved until you are back online.
        </p>
      )}
      {install && (
        <button
          type="button"
          onClick={() => void installNow()}
          className="inline-flex min-h-10 items-center rounded-lg border border-line bg-surface px-3 py-2 text-sm font-medium text-brand-700 hover:bg-brand-50"
        >
          Install app
        </button>
      )}
    </div>
  )
}
