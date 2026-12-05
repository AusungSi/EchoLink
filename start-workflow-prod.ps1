[CmdletBinding()]
param(
    [string]$RuntimeRoot,
    [string]$PythonExe,
    [string]$JavaJar,
    [switch]$BuildJava
)
$script = Join-Path $PSScriptRoot 'start-workflow-dev.ps1'
& $script -RuntimeRoot $RuntimeRoot -PythonExe $PythonExe -JavaJar $JavaJar -BuildJava:$BuildJava -PythonProduction
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
