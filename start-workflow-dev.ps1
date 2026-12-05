[CmdletBinding()]
param(
    [string]$RuntimeRoot,
    [string]$PythonExe,
    [string]$JavaJar,
    [string]$Rscript,
    [string]$RadiomicsPython,
    [int]$WebPort = 28000,
    [int]$JavaPort = 28080,
    [int]$PythonPort = 25000,
    [int]$MySqlPort = 24001,
    [int]$RedisPort = 26379,
    [switch]$BuildJava,
    [switch]$PythonProduction
)
$ErrorActionPreference = 'Stop'
$project = $PSScriptRoot
$workspace = Split-Path (Split-Path $project -Parent) -Parent
if (-not $RuntimeRoot) { $RuntimeRoot = Join-Path $workspace 'runtime\workflow-dev' }
$root = [IO.Path]::GetFullPath($RuntimeRoot)
if ($root -notmatch '^[A-Za-z]:\\[A-Za-z0-9_.\\-]+$') { throw 'RuntimeRoot must be an absolute path without spaces or non-ASCII characters.' }
$verification = Join-Path $workspace 'runtime\verify'
$tools = Join-Path $workspace 'runtime\workflow-tools'
if (-not $PythonExe) { $PythonExe = Join-Path $verification 'venv\Scripts\python.exe' }
if (-not $RadiomicsPython) { $RadiomicsPython = Join-Path $tools 'radiomics\Scripts\python.exe' }
if (-not $Rscript) {
    $found = Get-ChildItem -LiteralPath (Join-Path $tools 'R') -Recurse -Filter Rscript.exe -File -ErrorAction SilentlyContinue | Select-Object -First 1
    $Rscript = if ($found) { $found.FullName } else { Join-Path $tools 'R\bin\Rscript.exe' }
}
$mysqlBin = 'C:\Program Files\MySQL\MySQL Server 8.4\bin'
$mysqlCli = Join-Path $mysqlBin 'mysql.exe'
$mysqlDaemon = Join-Path $mysqlBin 'mysqld.exe'
$javaHome = Join-Path $project 'tools\jdk8u492-b09'
$redis = Join-Path $project 'tools\redis\Redis-8.6.3-Windows-x64-msys2\redis-server.exe'
$node = (Get-Command node.exe).Source
foreach ($file in @($PythonExe,$mysqlCli,$mysqlDaemon,(Join-Path $javaHome 'bin\java.exe'),$redis,(Join-Path $project 'ruoyi-ui\node_modules\@vue\cli-service\bin\vue-cli-service.js'))) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing required executable or dependency: $file" }
}
foreach ($dir in '','logs','image','export','temp','uploads') { New-Item -Force -ItemType Directory -Path (Join-Path $root $dir) | Out-Null }
$logs = Join-Path $root 'logs'
if ($BuildJava) {
    $env:JAVA_HOME = $javaHome
    $mvn = Join-Path $project 'tools\apache-maven-3.9.9\bin\mvn.cmd'
    $settings = Join-Path $root 'maven-settings.xml'
    '<settings><mirrors><mirror><id>central-verification</id><mirrorOf>*</mirrorOf><url>https://repo.maven.apache.org/maven2</url></mirror></mirrors></settings>' | Set-Content -LiteralPath $settings -Encoding ascii
    & $mvn -B -ntp -s $settings "-Dmaven.repo.local=$verification\maven-repo" -f (Join-Path $project 'annotation-xxr\pom.xml') -DskipTests package
    if ($LASTEXITCODE -ne 0) { throw 'Java build failed.' }
    $JavaJar = Join-Path $project 'annotation-xxr\ruoyi-admin\target\ruoyi-admin.jar'
}
if (-not $JavaJar) { $JavaJar = Join-Path $verification 'java-source\ruoyi-admin\target\ruoyi-admin.jar' }
if (-not (Test-Path -LiteralPath $JavaJar -PathType Leaf)) { throw 'Use -BuildJava or provide the rebuilt Java jar via -JavaJar.' }

function Launch([string] $Name,[int] $Port,[string] $Executable,[string] $Arguments,[string] $WorkingDirectory) {
    $pidFile = Join-Path $logs "$Name.pid"
    $listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($listener) {
        $saved = if (Test-Path -LiteralPath $pidFile) { Get-Content -LiteralPath $pidFile }
        $listenerProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)"
        if ($saved -and ([string]$listener.OwningProcess -eq [string]$saved -or [string]$listenerProcess.ParentProcessId -eq [string]$saved -or $listenerProcess.CommandLine -like "*$root*")) { return }
        throw "Port $Port is used by another process. No existing process was stopped."
    }
    $p = Start-Process -FilePath $Executable -ArgumentList $Arguments -WorkingDirectory $WorkingDirectory -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $logs "$Name.out.log") -RedirectStandardError (Join-Path $logs "$Name.err.log")
    $p.Id | Set-Content -LiteralPath $pidFile
}

function Wait-Http([string]$Url, [string]$Name) {
    for ($i = 0; $i -lt 70; $i++) {
        try { if ((Invoke-WebRequest -Uri $Url -TimeoutSec 2).StatusCode -eq 200) { return } } catch {}
        Start-Sleep -Seconds 1
    }
    throw "$Name did not become ready. Inspect $logs."
}

function Secret([string]$Name) {
    $file = Join-Path $root $Name
    if (-not (Test-Path -LiteralPath $file)) { [Guid]::NewGuid().ToString('N') | Set-Content -LiteralPath $file -Encoding ascii }
    return (Get-Content -LiteralPath $file -Raw).Trim()
}

$data = Join-Path $root 'mysql-data'
$seeded = Join-Path $root 'demo-seeded.txt'
$boot = Join-Path $root 'mysql-bootstrap.sql'
if (-not (Test-Path -LiteralPath $data)) {
    Get-Content -LiteralPath (Join-Path $project 'annotation-xxr\sql\init-dev-db.sql') -Raw | Set-Content -LiteralPath $boot -Encoding ascii
    & $mysqlDaemon --no-defaults --initialize-insecure "--datadir=$data" --console
    if ($LASTEXITCODE -ne 0) { throw 'Could not initialize isolated MySQL.' }
}
$bootArg = if (-not (Test-Path -LiteralPath $seeded)) { " --init-file=$boot" } else { '' }
Launch 'mysql' $MySqlPort $mysqlDaemon "--no-defaults --datadir=$data --bind-address=127.0.0.1 --port=$MySqlPort --mysqlx=OFF --console$bootArg" $root
$dbPassword = Secret 'db-password.txt'
# Bootstrap the application account with the temporary empty-password root created by
# --initialize-insecure. Do not put the application password in MYSQL_PWD until
# after the root bootstrap; otherwise MySQL interprets it as root's password.
Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue
$rootUserArgs = @('--no-defaults','--protocol=TCP','--host=127.0.0.1',"--port=$MySqlPort",'--user=root','--batch','--skip-column-names')
$userSql = Join-Path $root 'db-user-bootstrap.sql'
@"
CREATE USER IF NOT EXISTS 'kelin_dev'@'localhost' IDENTIFIED BY '$dbPassword';
CREATE USER IF NOT EXISTS 'kelin_dev'@'127.0.0.1' IDENTIFIED BY '$dbPassword';
ALTER USER 'kelin_dev'@'localhost' IDENTIFIED BY '$dbPassword';
ALTER USER 'kelin_dev'@'127.0.0.1' IDENTIFIED BY '$dbPassword';
GRANT ALL PRIVILEGES ON ry_dev.* TO 'kelin_dev'@'localhost';
GRANT ALL PRIVILEGES ON ry_dev.* TO 'kelin_dev'@'127.0.0.1';
FLUSH PRIVILEGES;
"@ | Set-Content -LiteralPath $userSql -Encoding ascii
& $mysqlCli @rootUserArgs --execute "source $($userSql.Replace('\','/'))" 2>$null
# Lock the temporary root account only after the application user exists. Existing
# seeded runtimes may already have root locked; that is intentionally non-fatal.
& $mysqlCli @rootUserArgs --execute "ALTER USER 'root'@'localhost' ACCOUNT LOCK;" 2>$null
$env:MYSQL_PWD = $dbPassword
$mysqlArgs = @('--no-defaults','--protocol=TCP','--host=127.0.0.1',"--port=$MySqlPort",'--user=kelin_dev','--database=ry_dev','--batch','--skip-column-names')
$connected = $false
for ($i = 0; $i -lt 30; $i++) {
    $count = & $mysqlCli @mysqlArgs --execute "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='ry_dev';" 2>$null
    if ($LASTEXITCODE -eq 0) { $connected = $true; break }
    Start-Sleep -Seconds 1
}
if (-not $connected) { throw "MySQL unavailable; see $logs." }
if (-not (Test-Path -LiteralPath $seeded)) {
    if ([int]$count -ne 0) { throw 'This database already contains tables. Refusing to run the demo dump over existing data.' }
    $sql = Join-Path $root 'seed.sql'
    Copy-Item -LiteralPath (Join-Path $project 'annotation-xxr\sql\ry.sql') -Destination $sql
    & $mysqlCli @mysqlArgs --default-character-set=utf8mb4 --execute "source $($sql.Replace('\','/'))"
    if ($LASTEXITCODE -ne 0) { throw 'Could not import the demo database. Use a new RuntimeRoot to retry.' }
    'Initialized without modifying any existing database.' | Set-Content -LiteralPath $seeded -Encoding ascii
}
$imageSchema = Join-Path $project 'annotation-xxr\sql\ana_image.sql'
if (Test-Path -LiteralPath $imageSchema) {
    # MySQL on Windows cannot reliably open a source file through a path containing
    # the Chinese repository directory, so stage this tiny migration under the
    # ASCII-only runtime root first.
    $imageSchemaRuntime = Join-Path $root 'ana_image.sql'
    Copy-Item -LiteralPath $imageSchema -Destination $imageSchemaRuntime -Force
    & $mysqlCli @mysqlArgs --default-character-set=utf8mb4 --execute "source $($imageSchemaRuntime.Replace('\','/'))"
    if ($LASTEXITCODE -ne 0) { throw 'Could not install ana_image schema.' }
}
Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue
$redisConfig = Join-Path $root 'redis.conf'
"bind 127.0.0.1`nport $RedisPort`nsave `"`"`nappendonly no`n" | Set-Content -LiteralPath $redisConfig -Encoding ascii
Launch 'redis' $RedisPort $redis 'redis.conf' $root

$key = Secret 'service-key.txt'
$tokenSecret = Secret 'token-secret.txt'
$desktop = Secret 'desktop-token.txt'
$env:MYSQL_URL = "jdbc:mysql://127.0.0.1:$MySqlPort/ry_dev?useUnicode=true&characterEncoding=utf8&useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=GMT%2B8"
$env:MYSQL_USERNAME = 'kelin_dev'
$env:MYSQL_PASSWORD = $dbPassword
$jar = Join-Path $root 'ruoyi-admin-workflow.jar'
if (-not (Get-NetTCPConnection -LocalPort $JavaPort -State Listen -ErrorAction SilentlyContinue)) { Copy-Item -LiteralPath $JavaJar -Destination $jar -Force }
Launch 'java' $JavaPort (Join-Path $javaHome 'bin\java.exe') "-Xms128m -Xmx768m -jar $jar --server.address=127.0.0.1 --server.port=$JavaPort --spring.redis.host=127.0.0.1 --spring.redis.port=$RedisPort --ruoyi.profile=$root\uploads --ruoyi.apiKey=$key --token.secret=$tokenSecret --ruoyi.python-server=http://127.0.0.1:$PythonPort" $root
Wait-Http "http://127.0.0.1:$JavaPort/captchaImage" 'Java'
$base = "http://127.0.0.1:$JavaPort"
$cfg = @{
    API_KEY=$key; BASE_URL=$base; WEB_URL=$base; HOST="http://127.0.0.1:$PythonPort"; IMAGE_MAX_SIZE=16777216;
    UPLOAD_FOLDER=(Join-Path $root 'image'); EXPORT_FOLDER=(Join-Path $root 'export'); TEMP_FOLDER=(Join-Path $root 'temp');
    RSCRIPT=$Rscript; RADIOMICS_PYTHON=$RadiomicsPython; R_EXE_PATH=''; R_HOME=''; R_SCRIPT_PATH=''; WORKFLOW_JOB_RETENTION_SECONDS=604800;
    WORKFLOW_REQUIRE_BRIDGE_AUTH=$true; DESKTOP_UPLOAD_TOKEN=$desktop; FILE_REQUEST_BASE_URL='/images'; LAW='lawskernels.npy';
    server=@{host='127.0.0.1';port=$PythonPort;'data-server-url'=$base;apikey=$key}
}
$config = Join-Path $root 'workflow-config.json'
$cfg | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $config -Encoding utf8
$env:PYTHONDONTWRITEBYTECODE='1'
$env:ECHOLINK_CONFIG_FILE = $config
if ($PythonProduction) {
    & $PythonExe -c "import waitress" 2>$null
    if ($LASTEXITCODE -ne 0) { throw 'PythonProduction requires waitress. Install Server/requirements-prod.txt in the selected Python environment.' }
    $pythonArguments = "-m waitress --listen=127.0.0.1:$PythonPort --threads=8 flask_server.wsgi:app"
} else {
    $entry = Join-Path $project 'Server\flask_server\utils\app.py'
    $pythonArguments = "`"$entry`" --config-file $config"
}
Launch 'python' $PythonPort $PythonExe $pythonArguments (Join-Path $project 'Server')
Wait-Http "http://127.0.0.1:$PythonPort/server/control/ready" 'Python'
$env:VUE_APP_BASE_API = '/java-api'
$env:ECHOLINK_JAVA_TARGET = $base
$env:ECHOLINK_PYTHON_TARGET = "http://127.0.0.1:$PythonPort"
$env:VUE_APP_DATASET_IMAGE_ROOT = (Join-Path $root 'image').Replace('\','/')
Launch 'web' $WebPort $node "--openssl-legacy-provider .\node_modules\@vue\cli-service\bin\vue-cli-service.js serve --host 127.0.0.1 --port $WebPort" (Join-Path $project 'ruoyi-ui')
Wait-Http "http://127.0.0.1:$WebPort/" 'Web'
@{ web="http://127.0.0.1:$WebPort"; java=$base; python="http://127.0.0.1:$PythonPort"; mysqlPort=$MySqlPort; r=(Test-Path -LiteralPath $Rscript); radiomics=(Test-Path -LiteralPath $RadiomicsPython) } |
    ConvertTo-Json | Set-Content -LiteralPath (Join-Path $root 'ready.json') -Encoding utf8
Write-Host "Web: http://127.0.0.1:$WebPort/"
Write-Host "Run start-slicer-dev.ps1 -WorkflowRuntime $root to attach Slicer."
if (-not (Test-Path -LiteralPath $Rscript)) { Write-Warning 'Rscript not found; R tasks will report an explicit dependency error.' }
if (-not (Test-Path -LiteralPath $RadiomicsPython)) { Write-Warning 'PyRadiomics Python not found; radiomics tasks will report an explicit dependency error.' }
