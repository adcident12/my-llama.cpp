# Starts the sign-in services that the tray does not: :4571 llama-stroller MCP and :4580 Video Studio.
# Run hidden from the user Startup folder ("Llama Services.lnk", added 2026-12-09). No admin needed.
# Each service is skipped when its port already listens, so running this twice never makes duplicates.
# Launcher log: logs\services\start-services.log. Service output: logs\services\<name>.out.log / .err.log
# (a subfolder, so a log shipper's logs\*.log glob does not pick them up).
param(
  [string]$Only = '',               # run just one entry by name (for testing)
  [string]$Name, [int]$Port, [string]$Script, [string]$WorkDir   # or a custom entry (for testing)
)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$LogDir = Join-Path $Root 'logs\services'
New-Item -ItemType Directory -Force $LogDir | Out-Null
$LauncherLog = Join-Path $LogDir 'start-services.log'

function Write-Line([string]$msg) {
  $line = "{0} {1}" -f (Get-Date -Format 'yyyy-MM-ddTHH:mm:ss'), $msg
  Add-Content -Path $LauncherLog -Value $line -Encoding UTF8
  Write-Output $line
}

function Test-Listening([int]$p) {
  $c = New-Object System.Net.Sockets.TcpClient
  try {
    $ar = $c.BeginConnect('127.0.0.1', $p, $null, $null)
    if (-not $ar.AsyncWaitHandle.WaitOne(1500)) { return $false }
    $c.EndConnect($ar); return $true
  } catch { return $false } finally { $c.Close() }
}

$services = @(
  @{ Name = 'mcp-server';   Port = 4571; Script = (Join-Path $Root 'mcp-server.js'); WorkDir = $Root },
  @{ Name = 'video-studio'; Port = 4580; Script = 'C:\Users\Rockman\Documents\video-studio\server.js'; WorkDir = 'C:\Users\Rockman\Documents\video-studio' }
)
if ($Name) { $services = @(@{ Name = $Name; Port = $Port; Script = $Script; WorkDir = $WorkDir }) }
elseif ($Only) { $services = @($services | Where-Object { $_.Name -eq $Only }) }

$node = (Get-Command node -ErrorAction SilentlyContinue).Source
if (-not $node) { $node = 'C:\Program Files\nodejs\node.exe' }

foreach ($s in $services) {
  try {
    if (Test-Listening $s.Port) { Write-Line "skip $($s.Name): :$($s.Port) already listening"; continue }
    if (-not (Test-Path $s.Script)) { Write-Line "ERROR $($s.Name): script not found: $($s.Script)"; continue }
    $out = Join-Path $LogDir "$($s.Name).out.log"
    $err = Join-Path $LogDir "$($s.Name).err.log"
    $p = Start-Process -FilePath $node -ArgumentList "`"$($s.Script)`"" -WorkingDirectory $s.WorkDir `
      -WindowStyle Hidden -RedirectStandardOutput $out -RedirectStandardError $err -PassThru
    $up = $false
    for ($i = 0; $i -lt 20 -and -not $up; $i++) { Start-Sleep -Milliseconds 500; $up = Test-Listening $s.Port }
    if ($up) { Write-Line "started $($s.Name) pid $($p.Id), :$($s.Port) listening" }
    elseif ($p.HasExited) { Write-Line "ERROR $($s.Name) exited with code $($p.ExitCode), see $($s.Name).err.log" }
    else { Write-Line "WARN $($s.Name) pid $($p.Id) started but :$($s.Port) not listening after 10 s" }
  } catch {
    Write-Line "ERROR $($s.Name): $($_.Exception.Message)"
  }
}
exit 0
