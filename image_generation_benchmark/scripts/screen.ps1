param(
    [string]$Installation = 'E:/LanguageVideoComfyBenchmark',
    [string]$RuntimePython,
    [string[]]$Models = @('lightning', 'sdxl', 'schnell', 'klein')
)
$ErrorActionPreference = 'Stop'
if (-not $RuntimePython) { $RuntimePython = Join-Path $Installation '.venv/Scripts/python.exe' }
$downloader = Join-Path $PSScriptRoot 'download.py'
$runner = Join-Path $PSScriptRoot 'benchmark.py'
foreach ($model in $Models) {
    & $RuntimePython $downloader $Installation $model
    if ($LASTEXITCODE -ne 0) { throw "Download failed for $model" }
    & $RuntimePython $runner --installation $Installation --python $RuntimePython --round 1 --model $model
    if ($LASTEXITCODE -ne 0) { throw "Screening failed for $model" }
    & $RuntimePython (Join-Path $PSScriptRoot 'contact_sheets.py')
    if ($LASTEXITCODE -ne 0) { throw "Contact sheet failed for $model" }
}
