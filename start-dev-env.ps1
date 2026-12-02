$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$runtimeRoot = "D:\project\kelin\runtime"
$toolsRoot = Join-Path $projectRoot "tools"

$env:MYSQL_URL = "jdbc:mysql://127.0.0.1:3306/ry_dev?useUnicode=true&characterEncoding=utf8&zeroDateTimeBehavior=convertToNull&useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=GMT%2B8"
$env:MYSQL_USERNAME = "kelin_dev"
if (-not $env:MYSQL_PASSWORD) { throw 'Set MYSQL_PASSWORD before starting the development environment.' }

$env:JAVA_PROJECT_PORT = "18080"
$env:PYTHON_PROJECT_PORT = "15000"
$env:UI_PROJECT_PORT = "18000"
$env:REDIS_PROJECT_PORT = "6379"
$env:JAVA_HOME = (Join-Path $toolsRoot "jdk8u492-b09")
$env:MAVEN_HOME = (Join-Path $toolsRoot "apache-maven-3.9.9")
$env:Path = "$env:JAVA_HOME\bin;$env:MAVEN_HOME\bin;$env:Path"
if (-not $env:ECHOLINK_API_KEY) { throw 'Set ECHOLINK_API_KEY before starting the development environment.' }
if (-not $env:TOKEN_SECRET) { throw 'Set TOKEN_SECRET before starting the development environment.' }

New-Item -ItemType Directory -Force -Path $runtimeRoot | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $runtimeRoot "ruoyi\uploadPath") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $runtimeRoot "image") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $runtimeRoot "temp") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $runtimeRoot "export") | Out-Null

Write-Host "Development environment variables loaded."
Write-Host "MYSQL_URL=$env:MYSQL_URL"
Write-Host "MYSQL_USERNAME=$env:MYSQL_USERNAME"
Write-Host "JAVA_HOME=$env:JAVA_HOME"
Write-Host "MAVEN_HOME=$env:MAVEN_HOME"
Write-Host "JAVA backend port=$env:JAVA_PROJECT_PORT"
Write-Host "Python service port=$env:PYTHON_PROJECT_PORT"
Write-Host "Frontend port=$env:UI_PROJECT_PORT"
Write-Host "Redis port=$env:REDIS_PROJECT_PORT"
Write-Host ""
Write-Host "Next:"
Write-Host "1. .\\start-redis.ps1"
Write-Host "2. .\\start-java-build.ps1"
Write-Host "3. Start frontend and verify http://127.0.0.1:18080/captchaImage"
