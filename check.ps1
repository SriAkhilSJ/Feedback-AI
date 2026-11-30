# Project check — runs what exists today.
# Recorded as the intent's construction verification command.
#
# Every native command's exit code is checked: without that, `$ErrorActionPreference`
# only stops on PowerShell errors, a failing `npm run build` or `pytest` scrolled past,
# and the script exited 0 — so the gate could not fail (review-02 of u2-public-form).
$ErrorActionPreference = "Stop"

function Invoke-Gate($label, $command) {
    Write-Host "== $label =="
    & $command
    if ($LASTEXITCODE -ne 0) {
        Write-Host ("GATE FAILED: " + $label + " exited " + $LASTEXITCODE)
        exit $LASTEXITCODE
    }
}

Write-Host "== frontend lint =="
npm --prefix frontend run lint
if ($LASTEXITCODE -ne 0) { Write-Host "GATE FAILED: lint"; exit $LASTEXITCODE }

Write-Host "== frontend production build =="
npm --prefix frontend run build
if ($LASTEXITCODE -ne 0) { Write-Host "GATE FAILED: production build"; exit $LASTEXITCODE }

Write-Host "== frontend tests with coverage =="
npm --prefix frontend run test:coverage
if ($LASTEXITCODE -ne 0) { Write-Host "GATE FAILED: frontend tests or coverage"; exit $LASTEXITCODE }

Write-Host "== frontend bundle budget =="
npm --prefix frontend run check:bundle
if ($LASTEXITCODE -ne 0) { Write-Host "GATE FAILED: bundle budget"; exit $LASTEXITCODE }

Write-Host "== backend syntax =="
python -m compileall -q backend/app
if ($LASTEXITCODE -ne 0) { Write-Host "GATE FAILED: compileall"; exit $LASTEXITCODE }

if (Test-Path "backend/tests") {
    Write-Host "== backend tests with coverage =="
    python -m pytest backend/tests -q --cov=backend/app --cov-report=term-missing --cov-fail-under=80
    if ($LASTEXITCODE -ne 0) { Write-Host "GATE FAILED: tests or coverage"; exit $LASTEXITCODE }
} else {
    Write-Host "== backend tests: SKIPPED - backend/tests does not exist yet =="
    Write-Host "   The first Bolt creates the suite; until then this check cannot prove the unit."
}

Write-Host "== health probe (if the API is running) =="
# A degraded /health answers 503 on purpose, and a 503 must fail this check: the
# old catch treated it as "API not running" and exited 0, so a release whose
# public route could not serve passed the gate.
try {
    $r = Invoke-RestMethod -Uri "http://localhost:8000/health" -TimeoutSec 5
    Write-Host ("status=" + $r.status + " database_connected=" + $r.database_connected)
} catch {
    $response = $_.Exception.Response
    if ($response -and [int]$response.StatusCode -eq 503) {
        Write-Host "HEALTH FAILED: the API answered 503 (degraded). Read the body for the missing setting."
        exit 1
    }
    Write-Host "API not running; health probe skipped."
}
