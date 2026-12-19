param(
    [ValidateSet('local','yarn','test','analytics','dashboard','review','demo','verify','refine')][string]$Engine='local',
    [string]$Raw='data/raw',
    [string]$Out='runs/experiment',
    [int]$Size=10000,
    [int]$K=8,
    [int]$Iterations=15,
    [switch]$EvaluateOnly,
    [string]$QuestionId='16372430',
    [int]$Port=8000
)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$config = @{}
if (Test-Path -LiteralPath 'settings.local.json') {
    $config = Get-Content -Raw -Encoding UTF8 'settings.local.json' | ConvertFrom-Json
}
$python = $config.python
if (!$python) {
    $python = 'python'
    foreach ($candidate in @("$env:LOCALAPPDATA\Python\pythoncore-3.11-64\python.exe",
            "$env:USERPROFILE\AppData\Local\Python\pythoncore-3.11-64\python.exe",
            "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe")) {
        if (Test-Path -LiteralPath $candidate) { $python=$candidate; break }
    }
}
if ($Engine -eq 'demo') {
    & $python demo.py --port $Port
    exit $LASTEXITCODE
}
if ($Engine -eq 'verify') {
    & $python verify.py runs/real
    exit $LASTEXITCODE
}
if ($Engine -eq 'review') {
    & $python review.py $QuestionId
    exit $LASTEXITCODE
}
if ($Engine -eq 'test') {
    & $python -m unittest -v
    exit $LASTEXITCODE
}
if (!$PSBoundParameters.ContainsKey('Raw') -and $config.raw -and !(Test-Path "$Raw/Questions.csv")) {
    $Raw=$config.raw
}
if ($Engine -eq 'refine') {
    & $python experiment.py --raw $Raw
    exit $LASTEXITCODE
}
if ($Engine -eq 'analytics') {
    & $python analytics.py --raw $Raw
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
if ($Engine -in 'analytics','dashboard') {
    & $python dashboard.py
    exit $LASTEXITCODE
}
if ($Engine -eq 'yarn' -and !$EvaluateOnly) {
    if ($config.hadoop) { $env:HADOOP_HOME=$config.hadoop }
    if ($config.java) { $env:JAVA_HOME=$config.java }
    if (!$env:HADOOP_HOME -or !$env:JAVA_HOME) { throw 'Set HADOOP_HOME and JAVA_HOME or settings.local.json.' }
    & "$env:HADOOP_HOME\bin\hdfs.cmd" dfsadmin -safemode wait
    if ($LASTEXITCODE) { throw 'Check HDFS before running.' }
    & "$env:HADOOP_HOME\bin\yarn.cmd" node -list
    if ($LASTEXITCODE) { throw 'Check YARN before running.' }
}
$options = @('--raw',$Raw,'--out',$Out,'--size',$Size,'--k',$K,'--iterations',$Iterations,'--engine',$Engine)
if ($EvaluateOnly) { $options += '--evaluate-only' }
& $python run.py @options
exit $LASTEXITCODE
