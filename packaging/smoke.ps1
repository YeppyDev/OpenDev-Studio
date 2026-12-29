$ErrorActionPreference = 'Stop'
$setup = Get-Item 'dist/OpenDev-Studio-0.4.0-preview.1-x64.exe'
$expected = ((Get-Content dist/SHA256SUMS.txt) -split ' ')[0]
if ((Get-FileHash $setup.FullName).Hash -ne $expected) { throw 'Checksum mismatch' }
$root = Join-Path $env:LOCALAPPDATA 'Programs/OpenDev Studio'
if (Test-Path $root) { throw 'Run on a clean Windows test machine only' }
$install = Start-Process $setup.FullName -ArgumentList '/S' -Wait -PassThru
if ($install.ExitCode -ne 0) { throw 'Installation failed' }
$server = $null
try {
    $app = Join-Path $root 'app'
    $python = Join-Path $app 'python.exe'
    & $python -B -c "import studio, workspace, ctypes, ctypes.wintypes, webbrowser"
    if ($LASTEXITCODE -ne 0) { throw 'Embedded imports failed' }
    $server = Start-Process $python -WorkingDirectory $app -ArgumentList '-B studio.py --no-browser' -PassThru
    for ($i=0; $i -lt 20; $i++) {
        if ($server.HasExited) { throw 'Studio exited early' }
        try {
            $page = Invoke-WebRequest 'http://127.0.0.1:8765/' -TimeoutSec 3
            if ($page.Content -match 'OpenDev Studio' -and $page.Content -notmatch '__STUDIO_SESSION__') { break }
        } catch { Start-Sleep -Milliseconds 400 }
    }
    if ($i -eq 20) { throw 'Dashboard failed to start' }
    Write-Output 'Installed dashboard responded on loopback'
} finally {
    if ($server -and !$server.HasExited) { $server.Kill(); $server.WaitForExit() }
    $remove = Start-Process "$root\Uninstall.exe" -ArgumentList '/S' -Wait -PassThru
    if ($remove.ExitCode -ne 0 -or (Test-Path "$root\app\python.exe")) { throw 'Uninstall failed' }
}
