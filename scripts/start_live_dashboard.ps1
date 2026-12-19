$ErrorActionPreference = 'Stop'
$python = 'F:\CARLA_0.9.11\WindowsNoEditor\PythonAPI\examples\carla911_env\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw "CARLA Python 3.7 environment not found: $python" }
& $python (Join-Path $PSScriptRoot 'live_dashboard.py') '--port' '8765'
