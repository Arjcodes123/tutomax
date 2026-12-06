/** Registers the service worker (S2-13). Production builds only: in `vite dev` a cached shell would hide edits. */
export function registerServiceWorker(
  nav: Pick<Navigator, 'serviceWorker'> = navigator,
  isProd: boolean = import.meta.env.PROD,
): Promise<ServiceWorkerRegistration | null> {
  if (!isProd || !nav.serviceWorker) return Promise.resolve(null)
  return nav.serviceWorker.register('/sw.js', { scope: '/' }).catch(() => null)
}
