# Run one k6 script; writes reports/k6-<script>.html (dashboard) and -summary.json.
# The approval guard inside each script still decides whether any load is sent.
#
#   .\scripts\k6.ps1 -Script quickpizza-load -BaseUrl http://localhost:3333          # self-hosted, no approval
#   .\scripts\k6.ps1 -Script ebay-load -ApprovedTarget ebay -ApprovalRef "eBay #12345"  # only after approval
#   .\scripts\k6.ps1 -Script quickpizza-stress -Smoke -BaseUrl http://localhost:3333 # 1 user, 1 pass
param(
    [Parameter(Mandatory)][ValidateSet('quickpizza-load', 'quickpizza-stress', 'ebay-load', 'ebay-stress')]
    [string]$Script,
    [string]$ApprovedTarget = '',
    [string]$ApprovalRef = '',
    [string]$BaseUrl = '',
    [int]$PeakVus = 500,
    [int]$MaxRps = 100,
    [switch]$Smoke
)

$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
# Avast sets SSLKEYLOGFILE to its own pipe; k6 would log TLS keys into it.
Remove-Item Env:SSLKEYLOGFILE -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force reports | Out-Null
# k6 prints UTF-8 (✓ ✗ █ ↳ µs); make the console decode it as UTF-8, not code page 437.
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$env:K6_WEB_DASHBOARD = 'true'
$env:K6_WEB_DASHBOARD_OPEN = 'false'
$env:K6_WEB_DASHBOARD_EXPORT = "reports/k6-$Script.html"

# k6 writes the summary JSON itself; the terminal shows k6's own live progress bar and summary.
$k6Args = @('run', "k6/$Script.js", '--summary-export', "reports/k6-$Script-summary.json", '-e', "PEAK_VUS=$PeakVus", '-e', "MAX_RPS=$MaxRps")
if ($ApprovedTarget) { $k6Args += @('-e', "APPROVED_TARGET=$ApprovedTarget") }
if ($ApprovalRef) { $k6Args += @('-e', "APPROVAL_REF=$ApprovalRef") }
if ($BaseUrl) { $k6Args += @('-e', "BASE_URL=$BaseUrl") }
if ($Smoke) { $k6Args += @('-e', 'SMOKE=1') }

# Run k6 straight in the console: piping it (Tee-Object) turns off the live bar, colours and
# ✓/✗ symbols, and PowerShell re-decodes its UTF-8 output as code page 437 (Γ£ô).
& k6 @k6Args
exit $LASTEXITCODE
