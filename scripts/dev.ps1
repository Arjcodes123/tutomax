<#
.SYNOPSIS
  One-command dev start for Tutomax (S1-19): checks the database, frees stale ports, starts API and frontend.

.EXAMPLE
  .\scripts\dev.ps1                 # API on 8000 + Vite on 5173; Ctrl+C stops both
  .\scripts\dev.ps1 -Reset          # throw the dev DB away and re-seed first
  .\scripts\dev.ps1 -Empty          # throw the dev DB away, NO seed data, create the Platform Admin, start (asks for a password)
  .\scripts\dev.ps1 -Empty -AdminEmail me@example.test -AdminName "My Name"
  .\scripts\dev.ps1 -BackendPort 8010 -FrontendPort 5180
  .\scripts\dev.ps1 -NoFrontend     # API only
  .\scripts\dev.ps1 -NoIpLimits   # switch the per-IP OTP/forgot limits off (many tests from one machine)
  .\scripts\dev.ps1 -OutboxDir C:/temp/my-outbox   # private email outbox (sets TUTOMAX_OUTBOX_DIR)
  .\scripts\dev.ps1 -Stop           # stop the API that THIS port's previous run left behind
  .\scripts\dev.ps1 -Stop -BackendPort 8010   # same, for a run started with -BackendPort 8010

  -Empty is the demo from nothing: the academy, its admin, tutors and students are all created in the app. The password
  comes from TUTOMAX_PLATFORM_ADMIN_PASSWORD if you set it, else it is asked (typed hidden, never printed or saved).

  Environment you can set first: TUTOMAX_DATABASE_URL (private DB file), TUTOMAX_OUTBOX_DIR (private email outbox).
#>
param(
  [int]$BackendPort = 8000,
  [int]$FrontendPort = 5173,
  [switch]$Reset,
  [switch]$Empty,
  [string]$AdminEmail = 'platform.admin@tutomax.test',
  [string]$AdminName = 'Platform Admin',
  [switch]$NoFrontend,
  [switch]$Reload,
  [switch]$NoIpLimits,
  [string]$OutboxDir = '',
  [switch]$Stop
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root 'app\backend'
$frontend = Join-Path $root 'app\frontend'
$devDir = Join-Path $root '.dev'
# One pid file and one log per backend port, so two people (or two runs) on different ports never touch each other.
$pidFile = Join-Path $devDir "backend-$BackendPort.pid"
$logFile = Join-Path $devDir "backend-$BackendPort.log"
New-Item -ItemType Directory -Force $devDir | Out-Null

function Stop-Tree([int]$ProcId) { & taskkill /PID $ProcId /T /F 2>&1 | Out-Null }

function Get-PortHolder([int]$Port) {
  $c = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $c) { return $null }
  $p = Get-CimInstance Win32_Process -Filter "ProcessId=$($c.OwningProcess)" -ErrorAction SilentlyContinue
  [pscustomobject]@{ Pid = $c.OwningProcess; Name = $p.Name; Cmd = [string]$p.CommandLine }
}

function Free-Port([int]$Port, [string]$What, [string]$Pattern) {
  $h = Get-PortHolder $Port
  if (-not $h) { return }
  if ($h.Cmd -match $Pattern) {
    Write-Host "Port $Port is held by an old $What (pid $($h.Pid)). Stopping it." -ForegroundColor Yellow
    Stop-Tree $h.Pid
    Start-Sleep -Milliseconds 700
    if (Get-PortHolder $Port) { throw "Could not free port $Port." }
  } else {
    throw "Port $Port is used by another program (pid $($h.Pid), $($h.Name)). Close it or pick another port, e.g. -BackendPort $($Port + 10)."
  }
}

function Stop-Old {
  if (Test-Path $pidFile) {
    $old = [int](Get-Content $pidFile -ErrorAction SilentlyContinue)
    if ($old -and (Get-Process -Id $old -ErrorAction SilentlyContinue)) { Stop-Tree $old; Write-Host "Stopped backend pid $old." }
    Remove-Item $pidFile -ErrorAction SilentlyContinue
  }
}

if ($Stop) {
  Stop-Old
  Free-Port $BackendPort 'Tutomax API' 'app\.main:app'
  Write-Host 'Done.'; return
}

Stop-Old
Free-Port $BackendPort 'Tutomax API' 'app\.main:app'
if (-not $NoFrontend) { Free-Port $FrontendPort 'Vite server' 'vite' }

# ---- database ----
Push-Location $backend
try {
  if ($Empty) {
    # Demo from an empty database: new file from the migrations' schema, no seed, then the one account that cannot be
    # made in the app (CR-01: a Platform Admin is made by command only).
    if ($env:TUTOMAX_DATABASE_URL -and $env:TUTOMAX_DATABASE_URL -notmatch '^sqlite') {
      throw '-Empty deletes the database file, so it only works with SQLite. Unset TUTOMAX_DATABASE_URL or use a sqlite:/// file.'
    }
    $secret = $env:TUTOMAX_PLATFORM_ADMIN_PASSWORD
    if (-not $secret) {
      $first = Read-Host "Choose the Platform Admin password for $AdminEmail (8+ characters, a letter and a digit)" -AsSecureString
      $secret = [System.Net.NetworkCredential]::new('', $first).Password
    }
    & python -m app.db.devdb reset --no-seed
    if ($LASTEXITCODE -ne 0) { throw 'Database reset failed (see message above).' }
    $env:TUTOMAX_PLATFORM_ADMIN_PASSWORD = $secret
    try {
      & python -m app.platform.create_admin --email $AdminEmail --name $AdminName
      if ($LASTEXITCODE -ne 0) { throw 'Could not create the Platform Admin (see message above). Nothing was started.' }
    } finally {
      Remove-Item Env:TUTOMAX_PLATFORM_ADMIN_PASSWORD -ErrorAction SilentlyContinue   # not passed on to the API
    }
    Write-Host "Empty demo database ready. Sign in as $AdminEmail, choose + Onboard Academy and build the rest by clicking (README 5.2 on)." -ForegroundColor Green
  } elseif ($Reset) {
    & python -m app.db.devdb reset
    if ($LASTEXITCODE -ne 0) { throw 'Database reset failed (see message above).' }
  } else {
    $out = & python -m app.db.devdb status 2>&1
    $code = $LASTEXITCODE
    if ($code -eq 2) {
      Write-Host 'No dev database yet: creating and seeding it.' -ForegroundColor Yellow
      & python -m app.db.devdb reset
      if ($LASTEXITCODE -ne 0) { throw 'Database creation failed.' }
    } elseif ($code -eq 3) {
      Write-Host 'Database exists but is empty: seeding it.' -ForegroundColor Yellow
      & python -m app.seed
      if ($LASTEXITCODE -ne 0) { throw 'Seeding failed.' }
    } elseif ($code -eq 1) {
      Write-Host ($out -join "`n") -ForegroundColor Yellow
      $a = Read-Host 'The dev database is out of date. Delete it and re-seed now? (y/N)'
      if ($a -notmatch '^[yY]') { throw 'Not started. Run again with -Reset when you are ready.' }
      & python -m app.db.devdb reset
      if ($LASTEXITCODE -ne 0) { throw 'Database reset failed (see message above).' }
    } elseif ($code -ne 0) { throw "Database check failed: $out" }
  }

  # ---- backend ----
  $env:TUTOMAX_DEMO_MODE = '1'   # dev start only: allows ?today= on the dashboard and attendance (demo clock)
  if (-not $env:TUTOMAX_FRONTEND_URL) { $env:TUTOMAX_FRONTEND_URL = "http://localhost:$FrontendPort" }   # invite and reset links in the outbox point at THIS Vite port
  if ($OutboxDir) { $env:TUTOMAX_OUTBOX_DIR = $OutboxDir }
  if ($NoIpLimits) { $env:TUTOMAX_DISABLE_IP_LIMITS = '1' }
  $args = @('-m', 'uvicorn', 'app.main:app', '--port', $BackendPort)
  if ($Reload) { $args += '--reload' }
  $p = Start-Process -FilePath 'python' -ArgumentList $args -WorkingDirectory $backend -WindowStyle Hidden `
        -RedirectStandardOutput $logFile -RedirectStandardError "$logFile.err" -PassThru
  $p.Id | Set-Content $pidFile
} finally { Pop-Location }

$ok = $false
for ($i = 0; $i -lt 40 -and -not $ok; $i++) {
  Start-Sleep -Milliseconds 500
  if ($p.HasExited) { break }
  try { $ok = (Invoke-RestMethod "http://127.0.0.1:$BackendPort/api/health" -TimeoutSec 2).status -eq 'ok' } catch { }
}
if (-not $ok) {
  Write-Host 'The API did not start. Last log lines:' -ForegroundColor Red
  Get-Content "$logFile.err" -Tail 15 -ErrorAction SilentlyContinue
  Stop-Old; throw 'API failed to start.'
}
Write-Host "API ready:      http://localhost:$BackendPort/docs   (log: .dev\backend-$BackendPort.log.err)" -ForegroundColor Green

if ($NoFrontend) { Write-Host 'Frontend skipped. Stop the API with .\scripts\dev.ps1 -Stop'; return }

# ---- frontend (foreground; Ctrl+C ends the script and the API with it) ----
Push-Location $frontend
try {
  if (-not (Test-Path 'node_modules')) { Write-Host 'Installing frontend packages (first run)...'; & npm install }
  $env:API_TARGET = "http://127.0.0.1:$BackendPort"
  Write-Host "Frontend:       http://localhost:$FrontendPort   (Ctrl+C stops everything)" -ForegroundColor Green
  & npm run dev -- --port $FrontendPort --strictPort
} finally {
  Pop-Location
  Stop-Old
}
