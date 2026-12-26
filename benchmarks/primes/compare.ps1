# A short, local two-round comparison of the two Windows builds.
param(
    [ValidateRange(5,10000000)][int] $Limit = 1000000,
    [ValidateRange(0,63)][int] $Cpu = 6
)
$ErrorActionPreference = 'Stop'
$directory = Join-Path $PSScriptRoot '..\..\build\primes\windows'
$rates = @{ astra = 0.0; clang = 0.0 }
$signature = $null
$culture = [System.Globalization.CultureInfo]::InvariantCulture
foreach ($method in 'clang', 'astra', 'astra', 'clang') {
    $path = Join-Path $directory "$method.exe"
    if (-not (Test-Path -LiteralPath $path)) {
        throw 'Build the Windows comparison first with python benchmarks/primes/windows.py'
    }
    $line = & $path $Limit 5000 $Cpu
    if ($LASTEXITCODE -ne 0) { throw "$method failed with exit code $LASTEXITCODE" }
    $values = $line.Split(',')
    if ($values.Length -ne 6 -or [int]$values[0] -ne $Limit) { throw "Unexpected output $line" }
    $passes = [int64]$values[1]
    $seconds = [double]::Parse($values[2], $culture)
    if ($null -eq $signature) { $signature = $values[4] }
    if ($signature -ne $values[4]) { throw 'Sieve buffers disagree' }
    $rates[$method] += $passes / $seconds / 2
    Write-Output ('{0,-6} {1,9:N0} passes in {2:N5} seconds   {3,9:N1} passes/s   {4:N0} primes' -f
        $method, $passes, $seconds, ($passes / $seconds), [int]$values[3])
}
Write-Output ('Mean Astra throughput relative to upstream Clang   {0:N3}x' -f ($rates.astra / $rates.clang))
