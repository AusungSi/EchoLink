param(
    [string]$AdminUser = "root",
    [string]$AdminPassword,
    [string]$AppPassword = $env:MYSQL_PASSWORD
)

$ErrorActionPreference = "Stop"

if (-not $AdminPassword) { throw "Please provide -AdminPassword." }
if (-not $AppPassword) { throw "Set -AppPassword or MYSQL_PASSWORD." }

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$mysqlExe = "C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe"
$initSql = Join-Path $projectRoot "annotation-xxr\sql\init-dev-db.sql"
$rySql = Join-Path $projectRoot "annotation-xxr\sql\ry.sql"

if (-not (Test-Path $mysqlExe)) {
    throw "mysql.exe not found: $mysqlExe"
}

$env:MYSQL_PWD = $AdminPassword
New-Item -ItemType Directory -Force -Path (Join-Path $projectRoot "runtime") | Out-Null

try {
    & $mysqlExe -u $AdminUser -e "DROP DATABASE IF EXISTS ry_dev;"
    & $mysqlExe -u $AdminUser -e "CREATE DATABASE IF NOT EXISTS ry_dev DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
    $userSql = Join-Path $projectRoot 'runtime\dev-user-bootstrap.sql'
    @"
CREATE USER IF NOT EXISTS 'kelin_dev'@'localhost' IDENTIFIED BY '$AppPassword';
CREATE USER IF NOT EXISTS 'kelin_dev'@'127.0.0.1' IDENTIFIED BY '$AppPassword';
ALTER USER 'kelin_dev'@'localhost' IDENTIFIED BY '$AppPassword';
ALTER USER 'kelin_dev'@'127.0.0.1' IDENTIFIED BY '$AppPassword';
GRANT ALL PRIVILEGES ON ry_dev.* TO 'kelin_dev'@'localhost';
GRANT ALL PRIVILEGES ON ry_dev.* TO 'kelin_dev'@'127.0.0.1';
FLUSH PRIVILEGES;
"@ | Set-Content -LiteralPath $userSql -Encoding ascii
    & $mysqlExe -u $AdminUser -e "source $($userSql.Replace('\','/'))"

    # The bundled dump has foreign-key ordering issues, so import it in force mode
    # multiple times to let dependent tables succeed on later passes.
    for ($i = 1; $i -le 3; $i++) {
        Write-Host "Import pass $i..."
        & $mysqlExe -u $AdminUser --force ry_dev -e "source $($rySql.Replace('\','/'))"
    }

    & $mysqlExe -u $AdminUser -e "SELECT COUNT(*) AS table_count FROM information_schema.tables WHERE table_schema='ry_dev';"
    & $mysqlExe -u kelin_dev -D ry_dev -e "SELECT COUNT(*) AS user_count FROM sys_user;"
}
finally {
    Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue
}
