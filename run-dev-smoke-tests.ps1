[CmdletBinding()]
param(
  [string]$BackendBase = 'http://127.0.0.1:18080',
  [string]$PythonBase = 'http://127.0.0.1:15000',
  [string]$FrontendBase = 'http://127.0.0.1:18001',
  [string]$Username = 'admin',
  [string]$Password = 'admin123',
  [string]$RuntimeImageRoot = 'D:\project\kelin\runtime\image'
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

function Add-Result {
  param(
    [System.Collections.Generic.List[object]]$Results,
    [string]$Name,
    [bool]$Passed,
    [string]$Detail
  )

  $Results.Add([pscustomobject]@{
      Name = $Name
      Passed = $Passed
      Detail = $Detail
    }) | Out-Null
}

function Invoke-Json {
  param(
    [string]$Method,
    [string]$Uri,
    [hashtable]$Headers = $null,
    $Body = $null,
    [int]$TimeoutSec = 15
  )

  $invokeParams = @{
    Method = $Method
    Uri = $Uri
    TimeoutSec = $TimeoutSec
    Headers = $Headers
  }

  if ($null -ne $Body) {
    if ($Body -is [string]) {
      $invokeParams['Body'] = $Body
    } else {
      $invokeParams['Body'] = ($Body | ConvertTo-Json -Depth 20)
    }
    $invokeParams['ContentType'] = 'application/json'
  }

  return Invoke-RestMethod @invokeParams
}

function Test-Port {
  param([int]$Port)
  return [bool](Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
}

function Get-HexId {
  param([string]$Id)
  return ('{0:X}' -f [int64]$Id)
}

function Ensure-SampleFile {
  param([string]$Path)

  $pngBase64 = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO7Z0mQAAAAASUVORK5CYII='
  $bytes = [Convert]::FromBase64String($pngBase64)
  [System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($Path)) | Out-Null
  [System.IO.File]::WriteAllBytes($Path, $bytes)
}

function Ensure-SampleDatasetData {
  param(
    [string]$DatasetId,
    [string[]]$ClassIds,
    [string]$Root
  )

  $datasetHex = Get-HexId $DatasetId
  $datasetRoot = Join-Path $Root $datasetHex
  $classHexes = @()
  foreach ($classId in $ClassIds) {
    if ([string]::IsNullOrWhiteSpace($classId)) {
      continue
    }
    $classHexes += (Get-HexId $classId)
  }
  if ($classHexes.Count -eq 0) {
    throw "Dataset $DatasetId has no class ids"
  }

  $caseNames = @('CASE_DEMO_001', 'CASE_DEMO_002')
  $modes = @('US', 'CEUS', 'PARA')
  $createdImages = @()

  foreach ($caseName in $caseNames) {
    foreach ($mode in $modes) {
      $imagePath = Join-Path $datasetRoot (Join-Path $classHexes[0] (Join-Path $caseName (Join-Path $mode 'image_0.png')))
      Ensure-SampleFile -Path $imagePath
      $createdImages += $imagePath
    }
  }

  $maskPath = Join-Path $datasetRoot (Join-Path $classHexes[0] 'CASE_DEMO_001\US\mask\mask_0.png')
  Ensure-SampleFile -Path $maskPath

  if ($classHexes.Count -gt 1) {
    $secondaryImage = Join-Path $datasetRoot (Join-Path $classHexes[1] 'CASE_DEMO_B_001\US\image_0.png')
    Ensure-SampleFile -Path $secondaryImage
    $createdImages += $secondaryImage
  }

  return [pscustomobject]@{
    DatasetHex = $datasetHex
    DatasetRoot = $datasetRoot
    SampleImage = $createdImages[0]
    Images = $createdImages
  }
}

function Wait-ReindexComplete {
  param(
    [string]$PythonBaseUrl,
    [string]$DatasetId,
    [int]$TimeoutSec = 60
  )

  $deadline = (Get-Date).AddSeconds($TimeoutSec)
  while ((Get-Date) -lt $deadline) {
    $state = Invoke-Json -Method Get -Uri "$PythonBaseUrl/dataset/manage/reIndexes/state?taskId=$DatasetId"
    if ($state.code -eq 200 -and [int]$state.data -ge 100) {
      return $state
    }
    Start-Sleep -Milliseconds 500
  }

  throw "Timed out waiting for dataset $DatasetId reindex completion"
}

$results = New-Object 'System.Collections.Generic.List[object]'
$overallPassed = $true

foreach ($port in @(18080, 15000, 18001)) {
  $portOk = Test-Port -Port $port
  Add-Result -Results $results -Name "Port $port listening" -Passed $portOk -Detail ($(if ($portOk) { 'listening' } else { 'not listening' }))
  if (-not $portOk) {
    $overallPassed = $false
  }
}

$captcha = Invoke-Json -Method Get -Uri "$BackendBase/captchaImage"
Add-Result -Results $results -Name 'Backend captcha' -Passed ($captcha.code -eq 200) -Detail "code=$($captcha.code)"
if ($captcha.code -ne 200) { $overallPassed = $false }

$loginBody = @{
  username = $Username
  password = $Password
  code = ''
  uuid = ''
}
$login = Invoke-Json -Method Post -Uri "$BackendBase/login" -Body $loginBody
$tokenOk = ($login.code -eq 200 -and -not [string]::IsNullOrWhiteSpace($login.token))
Add-Result -Results $results -Name 'Backend login' -Passed $tokenOk -Detail "code=$($login.code)"
if (-not $tokenOk) {
  $overallPassed = $false
  throw 'Login failed; cannot continue smoke tests'
}

$authHeaders = @{ Authorization = "Bearer $($login.token)" }
$getInfo = Invoke-Json -Method Get -Uri "$BackendBase/getInfo" -Headers $authHeaders
Add-Result -Results $results -Name 'Backend getInfo' -Passed ($getInfo.code -eq 200) -Detail "roles=$($getInfo.roles -join ',')"
if ($getInfo.code -ne 200) { $overallPassed = $false }

$datasetsResp = Invoke-Json -Method Get -Uri "$BackendBase/anaDataSet/list" -Headers $authHeaders
$datasets = @($datasetsResp.data)
$datasetListOk = ($datasetsResp.code -eq 200 -and $datasets.Count -gt 0)
Add-Result -Results $results -Name 'Dataset list' -Passed $datasetListOk -Detail "count=$($datasets.Count)"
if (-not $datasetListOk) {
  $overallPassed = $false
  throw 'No datasets available for smoke test'
}

$sampleInfos = @()
foreach ($dataset in $datasets) {
  $classIds = @()
  if ($dataset.taskConfig -and $dataset.taskConfig.classes) {
    $classIds = @($dataset.taskConfig.classes | ForEach-Object { [string]$_.id })
  }
  $sampleInfo = Ensure-SampleDatasetData -DatasetId ([string]$dataset.id) -ClassIds $classIds -Root $RuntimeImageRoot
  $sampleInfos += [pscustomobject]@{
    Dataset = $dataset
    Sample = $sampleInfo
  }
  Add-Result -Results $results -Name "Sample data prepared: $($dataset.name)" -Passed $true -Detail $sampleInfo.DatasetRoot
}

$serverControl = Invoke-Json -Method Get -Uri "$PythonBase/server/control/info"
Add-Result -Results $results -Name 'Python server control' -Passed ($serverControl.code -eq 200 -and $serverControl.data -eq $true) -Detail "code=$($serverControl.code)"
if ($serverControl.code -ne 200) { $overallPassed = $false }

$pythonApiViaJava = Invoke-Json -Method Get -Uri "$BackendBase/pythonApi/server/control/info"
Add-Result -Results $results -Name 'Java proxy to Python' -Passed ($pythonApiViaJava.code -eq 200 -and $pythonApiViaJava.data -eq $true) -Detail "code=$($pythonApiViaJava.code)"
if ($pythonApiViaJava.code -ne 200) { $overallPassed = $false }

$pythonApiViaFrontend = Invoke-Json -Method Get -Uri "$FrontendBase/python/server/control/info"
Add-Result -Results $results -Name 'Frontend proxy to Python' -Passed ($pythonApiViaFrontend.code -eq 200 -and $pythonApiViaFrontend.data -eq $true) -Detail "code=$($pythonApiViaFrontend.code)"
if ($pythonApiViaFrontend.code -ne 200) { $overallPassed = $false }

foreach ($item in $sampleInfos) {
  $dataset = $item.Dataset
  $sample = $item.Sample

  $startReindex = Invoke-Json -Method Get -Uri "$PythonBase/dataset/manage/reIndexes?datasetId=$($dataset.id)"
  $reindexStarted = ($startReindex.code -eq 200)
  Add-Result -Results $results -Name "Reindex start: $($dataset.name)" -Passed $reindexStarted -Detail "$($startReindex.data)"
  if (-not $reindexStarted) {
    $overallPassed = $false
    continue
  }

  $state = Wait-ReindexComplete -PythonBaseUrl $PythonBase -DatasetId ([string]$dataset.id)
  Add-Result -Results $results -Name "Reindex finish: $($dataset.name)" -Passed ($state.code -eq 200 -and [int]$state.data -ge 100) -Detail "state=$($state.data)"
  if ($state.code -ne 200 -or [int]$state.data -lt 100) {
    $overallPassed = $false
  }

  $indexes = Invoke-Json -Method Get -Uri "$PythonBase/dataset/manage/indexes?datasetId=$($dataset.id)"
  $indexOk = ($indexes.code -eq 200 -and $indexes.data.fileTree.Count -gt 0 -and $indexes.data.case -gt 0)
  $indexDetail = "case=$($indexes.data.case), image=$($indexes.data.image), classes=$($indexes.data.fileClass.Count)"
  Add-Result -Results $results -Name "Dataset indexes: $($dataset.name)" -Passed $indexOk -Detail $indexDetail
  if (-not $indexOk) { $overallPassed = $false }

  $datasetHex = $sample.DatasetHex
  $pathInfo = Invoke-Json -Method Get -Uri "$PythonBase/dataset/manage/getPathFileNum?path=$datasetHex"
  $pathInfoOk = ($pathInfo.code -eq 200 -and $pathInfo.data.case -gt 0 -and $pathInfo.data.image -gt 0)
  Add-Result -Results $results -Name "Dataset counts: $($dataset.name)" -Passed $pathInfoOk -Detail ($pathInfo.data | ConvertTo-Json -Compress)
  if (-not $pathInfoOk) { $overallPassed = $false }

  $sampleImage = $sample.SampleImage
  $fileComm = Invoke-Json -Method Post -Uri "$FrontendBase/api/file-comm/send-request" -Body @{
    image_path = $sampleImage
    dataset_id = $dataset.id
    case_id = 'CASE_DEMO_001'
    action = 'load_image_and_annotate'
  }
  $fileCommOk = ($fileComm.success -eq $true)
  Add-Result -Results $results -Name "Frontend file-comm: $($dataset.name)" -Passed $fileCommOk -Detail ($fileComm.message)
  if (-not $fileCommOk) { $overallPassed = $false }

  $annotationStart = Invoke-Json -Method Post -Uri "$PythonBase/api/annotation/start" -Body @{
    image_path = $sampleImage
    dataset_id = $dataset.id
    case_id = 'CASE_DEMO_001'
  }
  $annotationStartOk = ($annotationStart.success -eq $true)
  Add-Result -Results $results -Name "Annotation start: $($dataset.name)" -Passed $annotationStartOk -Detail ($annotationStart.message)
  if (-not $annotationStartOk) { $overallPassed = $false }

  $annotationBatch = Invoke-Json -Method Post -Uri "$PythonBase/api/annotation/batch" -Body @{
    dataset_id = $dataset.id
    items = @(
      @{
        image_path = $sampleImage
        case_id = 'CASE_DEMO_001'
      }
    )
  }
  $annotationBatchOk = ($annotationBatch.success -eq $true)
  Add-Result -Results $results -Name "Annotation batch: $($dataset.name)" -Passed $annotationBatchOk -Detail ($annotationBatch.message)
  if (-not $annotationBatchOk) { $overallPassed = $false }
}

$summary = [pscustomobject]@{
  Passed = $overallPassed
  CheckedAt = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
  Results = $results
}

$summary | ConvertTo-Json -Depth 6

if (-not $overallPassed) {
  exit 1
}
