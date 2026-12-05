[CmdletBinding()]
param(
    [string]$SlicerExe,
    [string]$DependencyDir,
    [string]$WorkflowRuntime,
    [string]$WebViewPython,
    [string]$WebUrl = 'http://127.0.0.1:28000',
    [string]$AiServerUrl = 'http://127.0.0.1:15000',
    [string]$EmbedToken = $env:ECHOLINK_EMBED_TOKEN
)
$ErrorActionPreference = 'Stop'
$verificationRoot = Join-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) 'runtime\verify'
$knownBuilds = @(
    @{ Exe = 'D:\Slicer\3D Slicer 5.12.4\Slicer.exe'; Deps = (Join-Path $verificationRoot 'slicer-5.12.4\pydeps') },
    @{ Exe = (Join-Path $verificationRoot 'slicer-native\slicer-5.10.0\Slicer.exe'); Deps = (Join-Path $verificationRoot 'slicer-native\pydeps') }
)
if (-not $SlicerExe) {
    $preferred = $knownBuilds | Where-Object { Test-Path -LiteralPath $_.Exe -PathType Leaf } | Select-Object -First 1
    if ($preferred) { $SlicerExe = $preferred.Exe }
}
if (-not $SlicerExe -or -not (Test-Path -LiteralPath $SlicerExe -PathType Leaf)) {
    throw 'Specify -SlicerExe with the path to a complete Slicer installation (Slicer.exe).'
}
$SlicerExe = (Resolve-Path -LiteralPath $SlicerExe).Path
if (-not $DependencyDir) {
    $matching = $knownBuilds | Where-Object { $_.Exe -eq $SlicerExe -and (Test-Path -LiteralPath $_.Deps -PathType Container) } | Select-Object -First 1
    if ($matching) { $DependencyDir = $matching.Deps }
}
if ($DependencyDir) { $env:ECHOLINK_SLICER_DEPS = (Resolve-Path -LiteralPath $DependencyDir).Path }
if ($WorkflowRuntime) {
    $workflow = (Resolve-Path -LiteralPath $WorkflowRuntime).Path
    $ready = Get-Content -LiteralPath (Join-Path $workflow 'ready.json') -Raw | ConvertFrom-Json
    $WebUrl = $ready.web
    $AiServerUrl = $ready.python
    $env:DESKTOP_UPLOAD_TOKEN = (Get-Content -LiteralPath (Join-Path $workflow 'desktop-token.txt') -Raw).Trim()
    $env:ECHOLINK_WEBVIEW_DATA_DIR = Join-Path $workflow 'webview-profile'
}
if (-not $WebViewPython) {
    $sidecar = Join-Path (Split-Path $verificationRoot -Parent) 'workflow-tools\webview\Scripts\python.exe'
    if (Test-Path -LiteralPath $sidecar -PathType Leaf) { $WebViewPython = $sidecar }
}
if ($WebViewPython) { $env:ECHOLINK_WEBVIEW_PYTHON = (Resolve-Path -LiteralPath $WebViewPython).Path }
$env:ECHOLINK_WEB_URL = $WebUrl
if ($EmbedToken) { $env:ECHOLINK_EMBED_TOKEN = $EmbedToken }
$env:MEDSAM_AI_SERVER_URL = $AiServerUrl
$bootstrap = (Join-Path $PSScriptRoot 'EcholinkPlatform\load-echolink-slicer.py').Replace('\', '/').Replace("'", "\'")
$code = "import runpy; runpy.run_path('$bootstrap')"
& $SlicerExe --no-splash --disable-settings --ignore-slicerrc --python-code $code
