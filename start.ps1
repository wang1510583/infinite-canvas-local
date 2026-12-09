param([switch]$OpenBrowser)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$url = 'http://127.0.0.1:8013/'
$pidFile = Join-Path $root 'server.pid'
$listener = Get-NetTCPConnection -State Listen -LocalPort 8013 -ErrorAction SilentlyContinue
if ($listener) {
    $owner = Get-CimInstance Win32_Process -Filter "ProcessId=$($listener[0].OwningProcess)"
    if (-not $owner.CommandLine.Contains((Join-Path $root 'app\run_local.py'))) {
        throw 'Port 8013 is occupied by another application.'
    }
} else {
    $server = Start-Process -FilePath (Join-Path $root '.venv\Scripts\python.exe') -ArgumentList ('"' + (Join-Path $root 'app\run_local.py') + '"') -WorkingDirectory (Join-Path $root 'app') -WindowStyle Hidden -RedirectStandardOutput (Join-Path $root 'server.stdout.log') -RedirectStandardError (Join-Path $root 'server.stderr.log') -PassThru
    $server.Id | Set-Content -LiteralPath $pidFile
}
$ready = $false
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    try {
        $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200) { $ready = $true; break }
    } catch { Start-Sleep -Milliseconds 500 }
}
if (-not $ready) { throw "Startup failed. See $root\server.stderr.log" }
Write-Host "Infinite Canvas is running: $url"
if ($OpenBrowser) { Start-Process $url }
