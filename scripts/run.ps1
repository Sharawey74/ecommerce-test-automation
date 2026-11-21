# Full functional run: unit self-tests, then the 25 TCs one at a time, then a checklist.
# Usage (repo root):  .\scripts\run.ps1            add -Headless to hide the browser
param([switch]$Headless)

$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
# Avast sets SSLKEYLOGFILE to a named pipe that hangs Python's OpenSSL.
Remove-Item Env:SSLKEYLOGFILE -ErrorAction SilentlyContinue
if ($Headless) { $env:HEADLESS = '1' }

Write-Host '== Unit self-tests (no site traffic)'
python -m pytest tests/unit -q
if ($LASTEXITCODE -ne 0) { Write-Host 'Unit tests failed; functional suite not started.'; exit $LASTEXITCODE }

Write-Host '== Functional suite (automationexercise.com, one test at a time)'
python -m pytest tests/functional -m functional `
    --html=reports/functional.html --self-contained-html --junitxml=reports/junit.xml
$suiteExit = $LASTEXITCODE

Write-Host '== Checklist'
[xml]$junit = Get-Content reports/junit.xml
$counts = @{ pass = 0; FAIL = 0; skip = 0 }
foreach ($case in $junit.SelectNodes('//testcase')) {
    $status = if ($case.failure -or $case.error) { 'FAIL' } elseif ($case.skipped) { 'skip' } else { 'pass' }
    $counts[$status]++
    $note = if ($case.skipped) { " ($($case.skipped.message))" } else { '' }
    '{0,-5} {1}{2}' -f $status, $case.name, $note | Write-Host
}
Write-Host ("pass {0} | FAIL {1} | skip {2}" -f $counts.pass, $counts.FAIL, $counts.skip)

Write-Host '== Page-load timing (median per TC over all runs so far)'
python scripts/timing_report.py

exit $suiteExit
