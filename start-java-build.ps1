$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$annotationRoot = Join-Path $projectRoot "annotation-xxr"

. (Join-Path $projectRoot "start-dev-env.ps1")

Push-Location $annotationRoot
try {
    mvn -version
    mvn -DskipTests clean package
}
finally {
    Pop-Location
}

Write-Host "Build finished. Jar should be at annotation-xxr/ruoyi-admin/target/ruoyi-admin.jar"
