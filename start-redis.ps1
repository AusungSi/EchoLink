$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$redisRoot = Join-Path $projectRoot "tools\redis\Redis-8.6.3-Windows-x64-msys2"
$redisExe = Join-Path $redisRoot "redis-server.exe"
$runtimeRoot = "D:\project\kelin\runtime\redis"
$redisConf = Join-Path $runtimeRoot "redis-project.conf"
$redisData = Join-Path $runtimeRoot "data"

New-Item -ItemType Directory -Force -Path $runtimeRoot | Out-Null
New-Item -ItemType Directory -Force -Path $redisData | Out-Null

@"
bind 127.0.0.1
port 6379
dir ./data
dbfilename dump.rdb
appendonly no
logfile ./redis.log
"@ | Set-Content -Path $redisConf -Encoding ASCII

Start-Process -FilePath $redisExe `
    -ArgumentList "redis-project.conf" `
    -WorkingDirectory $runtimeRoot `
    -WindowStyle Hidden
Start-Sleep -Seconds 2
Write-Host "Redis started with config: $redisConf"
