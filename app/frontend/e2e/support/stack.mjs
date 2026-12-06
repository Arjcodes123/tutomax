// Starts a private Tutomax stack for the Playwright suite: own SQLite file, own outbox, own ports.
// E2E_MODE=empty (default): migrations only plus the Platform Admin setup command, no seed (the demo path).
// E2E_MODE=seed: the dev seed (used by the wireframe conformance run).
// Stays in the foreground; Playwright starts and stops it through `webServer`.
import { spawn, spawnSync } from 'node:child_process'
import { mkdirSync, rmSync } from 'node:fs'
import { dirname, join, sep } from 'node:path'
import { fileURLToPath } from 'node:url'
import { prepSeed } from './prep-seed.mjs'

const here = dirname(fileURLToPath(import.meta.url))
const front = join(here, '..', '..')
const back = join(front, '..', 'backend')
const run = process.env.E2E_RUN_DIR ?? join(front, 'e2e', '.run') // E2E_RUN_DIR: two people can run two stacks at once
const API = process.env.E2E_API_PORT ?? '8892'
const WEB = process.env.E2E_WEB_PORT ?? '5892'
const mode = process.env.E2E_MODE ?? 'empty'

rmSync(run, { recursive: true, force: true })
mkdirSync(join(run, 'outbox'), { recursive: true })

const env = {
  ...process.env,
  TUTOMAX_DATABASE_URL: `sqlite:///${join(run, 'db.sqlite').split(sep).join('/')}`,
  TUTOMAX_OUTBOX_DIR: join(run, 'outbox'),
  TUTOMAX_FRONTEND_URL: `http://localhost:${WEB}`,
  TUTOMAX_PLATFORM_ADMIN_PASSWORD: 'Tutomax#E2e1',
  TUTOMAX_SEED_PASSWORD: 'Tutomax#E2e1',
  TUTOMAX_DISABLE_IP_LIMITS: '1',
  PYTHONDONTWRITEBYTECODE: '1',
}
const py = (...args) => {
  const r = spawnSync('python', ['-m', ...args], { cwd: back, env, encoding: 'utf-8' })
  if (r.status !== 0) {
    console.error(r.stdout, r.stderr)
    process.exit(1)
  }
}
if (mode === 'seed') {
  py('app.db.devdb', 'reset')
} else {
  py('alembic', 'upgrade', 'head')
  py('app.platform.create_admin', '--email', 'owner@tutomax.test', '--name', 'Product Owner')
}

const kids = [spawn('python', ['-m', 'uvicorn', 'app.main:app', '--port', API], { cwd: back, env, stdio: 'inherit' })]
const stop = () => {
  for (const k of kids) if (k.pid) spawnSync('taskkill', ['/PID', String(k.pid), '/T', '/F'], { stdio: 'ignore' })
  process.exit(0)
}
process.on('SIGTERM', stop)
process.on('SIGINT', stop)
kids[0].on('exit', () => setTimeout(stop, 200))
for (let i = 0; i < 120; i++) {
  try { if ((await fetch(`http://127.0.0.1:${API}/api/health`)).ok) break } catch { /* not up yet */ }
  await new Promise((r) => setTimeout(r, 500))
}
if (mode === 'seed') await prepSeed({ api: `http://127.0.0.1:${API}`, back, env, run })
// The frontend starts last: Playwright waits for it, so the data is ready when the first test runs.
kids.push(
  spawn('node', [join(front, 'node_modules', 'vite', 'bin', 'vite.js'), '--strictPort', '--port', WEB], {
    cwd: front,
    env: { ...env, API_TARGET: `http://127.0.0.1:${API}` },
    stdio: 'inherit',
  }),
)
kids[1].on('exit', () => setTimeout(stop, 200))
console.log(`stack up: mode=${mode} api=${API} web=${WEB}`)
