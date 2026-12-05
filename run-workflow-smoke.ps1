[CmdletBinding()]
param([string]$WorkflowRuntime)
$ErrorActionPreference = 'Stop'
$project = $PSScriptRoot
$workspace = Split-Path (Split-Path $project -Parent) -Parent
if (-not $WorkflowRuntime) { $WorkflowRuntime = Join-Path $workspace 'runtime\workflow-dev' }
$runtime = (Resolve-Path -LiteralPath $WorkflowRuntime).Path
if (-not (Test-Path -LiteralPath (Join-Path $runtime 'demo-seeded.txt'))) { throw 'Run start-workflow-dev.ps1 first; this script is for an isolated demonstration database only.' }
$endpoints = Get-Content -LiteralPath (Join-Path $runtime 'ready.json') -Raw | ConvertFrom-Json
if ($endpoints.web -ne 'http://127.0.0.1:28000') { throw 'Use the default isolated web port for this test.' }
$mysqlPort = [int]$endpoints.mysqlPort
if (Get-NetTCPConnection -LocalPort 5555 -State Listen -ErrorAction SilentlyContinue) { throw 'Close the current EchoLink desktop session before running this test. No process was stopped.' }
$env:ECHOLINK_TEST_CASE_PREFIX = 'WF' + [Guid]::NewGuid().ToString('N').Substring(0,8)
$run = Join-Path $runtime ('acceptance-' + $env:ECHOLINK_TEST_CASE_PREFIX)
New-Item -ItemType Directory -Force -Path $run,(Join-Path $run 'tmp') | Out-Null
$env:ECHOLINK_TEST_ROOT = $run
$env:ECHOLINK_TEST_WEB = $endpoints.web
$env:ECHOLINK_TEST_IMAGE_COUNT = '7'
$env:ECHOLINK_WEB_URL = $endpoints.web
$env:MEDSAM_AI_SERVER_URL = $endpoints.python
$env:DESKTOP_UPLOAD_TOKEN = (Get-Content -LiteralPath (Join-Path $runtime 'desktop-token.txt') -Raw).Trim()
$env:ECHOLINK_SLICER_DEPS = Join-Path $workspace 'runtime\verify\slicer-5.12.4\pydeps'
$env:ECHOLINK_WEBVIEW_PYTHON = Join-Path $workspace 'runtime\workflow-tools\webview\Scripts\python.exe'
$env:ECHOLINK_WEBVIEW_DATA_DIR = Join-Path $run 'webview-profile'
$env:ECHOLINK_WEBVIEW_READY_FILE = Join-Path $run 'webview-ready.json'
$env:ECHOLINK_DISABLE_EMBEDDED_WEBVIEW = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $env:LOCALAPPDATA 'ms-playwright'
$env:TEMP = Join-Path $run 'tmp'
$env:TMP = $env:TEMP
$python = Join-Path $workspace 'runtime\verify\venv\Scripts\python.exe'
& $python (Join-Path $project 'Server\test\make_workflow_fixture.py')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$entry = (Join-Path $project 'EcholinkPlatform\Testing\workflow_e2e.py').Replace('\','/').Replace("'","\'")
$argument = '--no-splash --disable-settings --ignore-slicerrc --python-code "import runpy; runpy.run_path('''+$entry+''')"'
$p = Start-Process -FilePath 'D:\Slicer\3D Slicer 5.12.4\Slicer.exe' -ArgumentList $argument -WindowStyle Hidden -PassThru -WorkingDirectory $workspace `
  -RedirectStandardOutput (Join-Path $run 'native.out.log') -RedirectStandardError (Join-Path $run 'native.err.log')
$nativeReady = Join-Path $run 'native-ready.json'
for ($i=0; $i -lt 100; $i++) {
    if (Test-Path -LiteralPath $nativeReady) { break }
    if (Test-Path -LiteralPath (Join-Path $run 'native-result.json')) { break }
    Start-Sleep -Seconds 1
}
Write-Host "Test artifacts: $run"
if (-not (Test-Path -LiteralPath $nativeReady)) {
    Get-Content -LiteralPath (Join-Path $run 'native-result.json'),(Join-Path $run 'native.err.log') -Tail 18 -ErrorAction SilentlyContinue
    throw 'Native Slicer did not become ready.'
}
node (Join-Path $project 'workflow-smoke.mjs')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$nativeExited = $p.WaitForExit(15000)
$nativeSummary = Get-Content -LiteralPath (Join-Path $run 'native-result.json') -Raw -ErrorAction SilentlyContinue | ConvertFrom-Json -ErrorAction SilentlyContinue
if (-not $nativeExited) {
    if (-not $nativeSummary -or -not $nativeSummary.passed) { throw 'Native Slicer did not exit successfully.' }
    Write-Warning 'Slicer workflow passed but the test process did not exit within 15 seconds; stopping the isolated test process.'
    $p.Kill()
    $p.WaitForExit(5000)
} elseif ($p.ExitCode -ne 0) {
    if (-not $nativeSummary -or -not $nativeSummary.passed) { throw 'Native Slicer did not exit successfully.' }
    Write-Warning "Slicer process returned exit code $($p.ExitCode) after a passing native workflow result; accepting the workflow result."
}
$mysql = 'C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe'
$env:MYSQL_PWD = (Get-Content -LiteralPath (Join-Path $runtime 'db-password.txt') -Raw).Trim()
try {
    $cases = & $mysql --no-defaults --protocol=TCP --host=127.0.0.1 --port=$mysqlPort --user=kelin_dev --database=ry_dev --batch --skip-column-names --execute "SELECT COUNT(*) FROM ana_patient WHERE annotation_state='1' AND case_index LIKE '$($env:ECHOLINK_TEST_CASE_PREFIX)%';"
    if ($LASTEXITCODE -ne 0 -or [int]$cases -ne 6) { throw 'Expected all six synthetic cases to be written back.' }
    ([ordered]@{annotatedCases=[int]$cases; webViewMarker=(Test-Path -LiteralPath $env:ECHOLINK_WEBVIEW_READY_FILE); webViewEmbedded=(Test-Path -LiteralPath (Join-Path $run 'webview-embedded.json'))}) | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $run 'verification.json') -Encoding utf8
} finally {
    Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue
    Remove-Item Env:DESKTOP_UPLOAD_TOKEN -ErrorAction SilentlyContinue
}
