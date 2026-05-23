param(
    [string]$AdminUser = "root",
    [string]$AdminPassword
)

$ErrorActionPreference = "Stop"

if (-not $AdminPassword) {
    throw "Please provide -AdminPassword."
}

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$mysqlExe = "C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe"
$initSql = Join-Path $projectRoot "annotation-xxr\sql\init-dev-db.sql"
$rySql = Join-Path $projectRoot "annotation-xxr\sql\ry.sql"

if (-not (Test-Path $mysqlExe)) {
    throw "mysql.exe not found: $mysqlExe"
}

$env:MYSQL_PWD = $AdminPassword

try {
    & $mysqlExe -u $AdminUser -e "DROP DATABASE IF EXISTS ry_dev;"
    & $mysqlExe -u $AdminUser -e "source $($initSql.Replace('\','/'))"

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
