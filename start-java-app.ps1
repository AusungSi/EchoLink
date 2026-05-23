$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$jarPath = Join-Path $projectRoot "annotation-xxr\ruoyi-admin\target\ruoyi-admin.jar"

. (Join-Path $projectRoot "start-dev-env.ps1")

if (-not (Test-Path $jarPath)) {
    throw "Jar not found: $jarPath"
}

Start-Process -FilePath (Join-Path $env:JAVA_HOME "bin\java.exe") `
    -ArgumentList "-jar `"$jarPath`"" `
    -WindowStyle Hidden

Start-Sleep -Seconds 5
Write-Host "Java app launch requested: $jarPath"
