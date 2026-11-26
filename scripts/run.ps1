# Full functional run: unit self-tests, the 25 TCs one at a time, result tables, page-load medians.
# Usage (repo root):  .\scripts\run.ps1            add -Headless to hide the browser
#                     .\scripts\run.ps1 -UnitOnly  unit self-tests only (no site traffic)
param([switch]$Headless, [switch]$UnitOnly)

$ErrorActionPreference = 'Stop'
# Work from the repo root, but give the caller back their own folder and HEADLESS value at the end.
Push-Location (Split-Path $PSScriptRoot -Parent)
$OldHeadless = $env:HEADLESS
# Avast sets SSLKEYLOGFILE to a named pipe that hangs Python's OpenSSL.
Remove-Item Env:SSLKEYLOGFILE -ErrorAction SilentlyContinue
if ($Headless) { $env:HEADLESS = '1' }
New-Item -ItemType Directory -Force reports | Out-Null
# --live: one PASS / FAIL / SKIP line per test (src/vv/utils/live_report.py) instead of dots.
# --tb=short: one line per stack frame, so Selenium errors stay readable (also in the HTML report).
$PytestLive = @('-q', '--live', '--tb=short', '-p', 'no:cacheprovider', '-o', 'console_output_style=classic')

$Scenarios = @{
    TestTS1Login               = 'TS1 Login and account'
    TestTS2SearchFilter        = 'TS2 Product search and filter'
    TestTS3Cart                = 'TS3 Cart'
    TestTS4Checkout            = 'TS4 Checkout'
    TestTS5OrderConfirmation   = 'TS5 Order confirmation'
}
$StatusColour = @{ PASS = 'Green'; FAIL = 'Red'; SKIP = 'Yellow' }
$Total = [Diagnostics.Stopwatch]::StartNew()
$StepCount = if ($UnitOnly) { 2 } else { 4 }
$Step = 0

function Write-Banner([string]$Title) {
    $script:Step++
    Write-Host ''
    Write-Host ('=' * 78) -ForegroundColor DarkCyan
    Write-Host (" [{0}/{1}] {2}" -f $script:Step, $StepCount, $Title) -ForegroundColor Cyan
    Write-Host ('=' * 78) -ForegroundColor DarkCyan
}

function Write-Rule { Write-Host ('-' * 78) -ForegroundColor DarkGray }

# One row per <testcase> in a pytest JUnit XML file.
function Read-JUnit([string]$Path) {
    [xml]$xml = Get-Content $Path -Encoding UTF8
    foreach ($case in $xml.SelectNodes('//testcase')) {
        $status = 'PASS'; $reason = ''
        if ($case.failure) { $status = 'FAIL'; $reason = $case.failure.message }
        elseif ($case.error) { $status = 'FAIL'; $reason = 'error: ' + $case.error.message }
        elseif ($case.skipped) { $status = 'SKIP'; $reason = $case.skipped.message }
        $parts = $case.classname -split '\.'
        [pscustomobject]@{
            Module = ($parts | Where-Object { $_ -like 'test_*' } | Select-Object -First 1)
            Class  = $parts[-1]
            Name   = $case.name
            Time   = [double]$case.time
            Status = $status
            Reason = (($reason -split "`n")[0]).Trim()
        }
    }
}

function Write-Row([string]$Status, [string]$Id, [string]$Name, [double]$Seconds, [string]$Reason) {
    Write-Host ('  {0,-4} ' -f $Status) -ForegroundColor $StatusColour[$Status] -NoNewline
    $width = if ($Id) { 52 } else { 59 }
    if ($Name.Length -gt $width - 1) { $Name = $Name.Substring(0, $width - 4) + '...' }
    $label = if ($Id) { '{0,-7}{1}' -f $Id, $Name } else { $Name }
    $line = '{0,-59}{1,8:N2} s' -f $label, $Seconds
    Write-Host $line
    if ($Reason) {
        $short = if ($Reason.Length -gt 70) { $Reason.Substring(0, 67) + '...' } else { $Reason }
        Write-Host ("         -> {0}" -f $short) -ForegroundColor DarkGray
    }
}

function Write-Totals([object[]]$Rows, [string]$Label) {
    $pass = @($Rows | Where-Object Status -EQ 'PASS').Count
    $fail = @($Rows | Where-Object Status -EQ 'FAIL').Count
    $skip = @($Rows | Where-Object Status -EQ 'SKIP').Count
    $time = ($Rows | Measure-Object Time -Sum).Sum
    Write-Rule
    Write-Host ('  {0}: {1} executed | ' -f $Label, $Rows.Count) -NoNewline
    Write-Host ("{0} passed" -f $pass) -ForegroundColor Green -NoNewline
    Write-Host ' | ' -NoNewline
    Write-Host ("{0} failed" -f $fail) -ForegroundColor $(if ($fail) { 'Red' } else { 'Gray' }) -NoNewline
    Write-Host ' | ' -NoNewline
    Write-Host ("{0} skipped" -f $skip) -ForegroundColor $(if ($skip) { 'Yellow' } else { 'Gray' }) -NoNewline
    Write-Host (' | {0:N1} s' -f $time)
    [pscustomobject]@{ Total = $Rows.Count; Pass = $pass; Fail = $fail; Skip = $skip; Time = $time }
}

# Group table: one line per module / scenario with its counts.
function Write-GroupTable([object[]]$Rows, [scriptblock]$Key, [string]$Header) {
    Write-Host ''
    Write-Host ('  {0,-34}{1,6}{2,7}{3,7}{4,7}{5,11}' -f $Header, 'Tests', 'Pass', 'Fail', 'Skip', 'Time') -ForegroundColor White
    Write-Rule
    foreach ($g in ($Rows | Group-Object $Key | Sort-Object Name)) {
        $f = @($g.Group | Where-Object Status -EQ 'FAIL').Count
        $line = '  {0,-34}{1,6}{2,7}{3,7}{4,7}{5,9:N1} s' -f $g.Name, $g.Count,
            @($g.Group | Where-Object Status -EQ 'PASS').Count, $f,
            @($g.Group | Where-Object Status -EQ 'SKIP').Count, ($g.Group | Measure-Object Time -Sum).Sum
        Write-Host $line -ForegroundColor $(if ($f) { 'Red' } else { 'Gray' })
    }
}

try {
# ---------------------------------------------------------------------------------------------
Write-Banner 'Unit self-tests (framework checks on local pages, no site traffic)'
# Delete each stage's old result file right before that stage, so a crashed run is never reported
# with the previous run's file (and -UnitOnly never touches the functional results).
Remove-Item reports/unit-junit.xml -ErrorAction SilentlyContinue
python -m pytest tests/unit @PytestLive --junitxml=reports/unit-junit.xml
$unitExit = $LASTEXITCODE
if (-not (Test-Path reports/unit-junit.xml)) { Write-Host 'No unit-test results written.' -ForegroundColor Red; exit 1 }

Write-Banner 'Unit test summary'
$unit = @(Read-JUnit reports/unit-junit.xml)
Write-GroupTable $unit { $_.Module } 'Module'
$unitTotals = Write-Totals $unit 'Unit tests'

if ($unitExit -ne 0) {
    Write-Host ''
    Write-Host '  Unit tests failed: functional suite NOT started.' -ForegroundColor Red
    exit $unitExit
}
if ($UnitOnly) { Write-Host ("`n  Done in {0:mm\:ss}." -f $Total.Elapsed); exit 0 }

# ---------------------------------------------------------------------------------------------
Write-Banner 'Functional suite (automationexercise.com, 25 TCs in 5 scenarios, one at a time)'
Remove-Item reports/junit.xml -ErrorAction SilentlyContinue
python -m pytest tests/functional -m functional @PytestLive `
    --html=reports/functional.html --self-contained-html --junitxml=reports/junit.xml
$suiteExit = $LASTEXITCODE
if (-not (Test-Path reports/junit.xml)) { Write-Host 'No functional results written.' -ForegroundColor Red; exit 1 }

Write-Banner 'Functional results and page-load timing'
$func = @(Read-JUnit reports/junit.xml)
foreach ($g in ($func | Group-Object { $Scenarios[$_.Class] } | Sort-Object Name)) {
    Write-Host ''
    Write-Host ("  {0}" -f $g.Name) -ForegroundColor White
    foreach ($r in $g.Group) {
        $id = if ($r.Name -match '^test_tc(\d+)_(\d+)_') { "TC$($Matches[1]).$($Matches[2])" } else { '' }
        $title = ($r.Name -replace '^test_tc\d+_\d+_', '') -replace '_', ' '
        Write-Row $r.Status $id $title $r.Time $r.Reason
    }
}
Write-GroupTable $func { $Scenarios[$_.Class] } 'Scenario'
$funcTotals = Write-Totals $func 'Functional'

Write-Host ''
Write-Host '  Page-load timing (median per TC, last run of each day)' -ForegroundColor White
Write-Rule
python scripts/timing_report.py

# ---------------------------------------------------------------------------------------------
Write-Host ''
Write-Host ('=' * 78) -ForegroundColor DarkCyan
Write-Host ' Summary' -ForegroundColor Cyan
Write-Host ('=' * 78) -ForegroundColor DarkCyan
'  {0,-14}{1,7}{2,7}{3,7}{4,7}' -f '', 'Tests', 'Pass', 'Fail', 'Skip' | Write-Host -ForegroundColor White
'  {0,-14}{1,7}{2,7}{3,7}{4,7}' -f 'Unit', $unitTotals.Total, $unitTotals.Pass, $unitTotals.Fail, $unitTotals.Skip | Write-Host
'  {0,-14}{1,7}{2,7}{3,7}{4,7}' -f 'Functional', $funcTotals.Total, $funcTotals.Pass, $funcTotals.Fail, $funcTotals.Skip | Write-Host
if ($funcTotals.Total) {
    # A skip (5xx, page never loaded, AJAX call unanswered) has no verdict, so show both rates.
    $judged = $funcTotals.Total - $funcTotals.Skip
    $ofJudged = if ($judged) { '{0:P0}' -f ($funcTotals.Fail / $judged) } else { 'n/a' }
    Write-Host ('  Functional failures: {0} of {1} TCs ({2:P0}); {0} of {3} with a verdict ({4})' -f `
        $funcTotals.Fail, $funcTotals.Total, ($funcTotals.Fail / $funcTotals.Total), $judged, $ofJudged)
    Write-Host '  A failure is a site defect; an unavailable site (5xx, no load, no answer) is a skip.' -ForegroundColor DarkGray
}
Write-Host ('  Total time: {0:mm\:ss}' -f $Total.Elapsed)
Write-Host '  Reports: reports/functional.html | reports/junit.xml | reports/unit-junit.xml | reports/timing.csv'

exit $suiteExit
}
finally {
    Pop-Location
    $env:HEADLESS = $OldHeadless
}
