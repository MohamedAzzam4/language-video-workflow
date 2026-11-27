param(
    [string]$Installation = 'E:/LanguageVideoComfyBenchmark',
    [string]$RuntimePython,
    [string[]]$Models = @('lightning', 'sdxl', 'schnell', 'klein')
)
$ErrorActionPreference = 'Stop'
if (-not $RuntimePython) { $RuntimePython = Join-Path $Installation '.venv/Scripts/python.exe' }
$downloader = Join-Path $PSScriptRoot 'download.py'
$runner = Join-Path $PSScriptRoot 'benchmark.py'
if (-not ('LocalBenchmark.BenchmarkExecutionState' -as [type])) {
    Add-Type -Name BenchmarkExecutionState -Namespace LocalBenchmark -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("kernel32.dll")]
public static extern uint SetThreadExecutionState(uint flags);
'@
}

# Keep the laptop awake only for this process. The user can still put it to sleep.
[void][LocalBenchmark.BenchmarkExecutionState]::SetThreadExecutionState(2147483649)
try {
    foreach ($model in $Models) {
        & $RuntimePython $downloader $Installation $model
        if ($LASTEXITCODE -ne 0) { throw "Download failed for $model" }
        & $RuntimePython $runner --installation $Installation --python $RuntimePython --round 1 --model $model
        if ($LASTEXITCODE -ne 0) { throw "Screening failed for $model" }
        & $RuntimePython (Join-Path $PSScriptRoot 'contact_sheets.py')
        if ($LASTEXITCODE -ne 0) { throw "Contact sheet failed for $model" }
    }
} finally {
    [void][LocalBenchmark.BenchmarkExecutionState]::SetThreadExecutionState(2147483648)
}
