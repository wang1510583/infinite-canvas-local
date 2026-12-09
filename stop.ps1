$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$listeners = Get-NetTCPConnection -State Listen -LocalPort 8013 -ErrorAction SilentlyContinue
foreach ($listener in $listeners) {
    $owner = Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)"
    if ($owner.CommandLine.Contains((Join-Path $root 'app\run_local.py'))) {
        Stop-Process -Id $owner.ProcessId
        Write-Host 'Infinite Canvas stopped.'
    } else { throw 'Port 8013 belongs to another application; it was left running.' }
}
if (Test-Path (Join-Path $root 'server.pid')) { Remove-Item -LiteralPath (Join-Path $root 'server.pid') }
