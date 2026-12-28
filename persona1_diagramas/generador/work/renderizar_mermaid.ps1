param(
    [Parameter(Mandatory = $true)]
    [string]$InputDirectory,
    [string]$OutputDirectory = ""
)

$ErrorActionPreference = "Continue"
if (Test-Path Variable:PSNativeCommandUseErrorActionPreference) {
    $PSNativeCommandUseErrorActionPreference = $false
}

$InputDirectory = (Resolve-Path -LiteralPath $InputDirectory).Path
if ([string]::IsNullOrWhiteSpace($OutputDirectory)) {
    $OutputDirectory = Join-Path (Split-Path -Parent $InputDirectory) "renderizados_local"
}
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$logDirectory = Join-Path $OutputDirectory "logs"
New-Item -ItemType Directory -Force -Path $logDirectory | Out-Null

$mmdcCommand = Get-Command mmdc.cmd -ErrorAction SilentlyContinue
if (-not $mmdcCommand) {
    $mmdcCommand = Get-Command mmdc -ErrorAction Stop
}
$mmdcPath = $mmdcCommand.Source

$results = @()
$files = Get-ChildItem -LiteralPath $InputDirectory -Filter "*.mmd" -File
foreach ($file in $files) {
    $png = Join-Path $OutputDirectory ($file.BaseName + ".png")
    $log = Join-Path $logDirectory ($file.BaseName + ".txt")
    $output = & $mmdcPath -i $file.FullName -o $png 2>&1
    $exitCode = $LASTEXITCODE
    ($output | Out-String).Trim() | Set-Content -LiteralPath $log -Encoding utf8
    $ok = ($exitCode -eq 0 -and (Test-Path -LiteralPath $png))
    $results += [pscustomobject]@{
        archivo = $file.Name
        renderizado = $ok
        codigo_salida = $exitCode
        png = if ($ok) { $png } else { "" }
        log = $log
    }
    if ($ok) { Write-Host "OK: $($file.Name)" -ForegroundColor Green }
    else { Write-Host "ERROR: $($file.Name) - revisa $log" -ForegroundColor Red }
}

$csvPath = Join-Path $OutputDirectory "validacion_renderizado.csv"
$results | Export-Csv -LiteralPath $csvPath -NoTypeInformation -Encoding utf8
$totalCount = @($files).Count
$okCount = @($results | Where-Object { $_.renderizado }).Count
$errorCount = @($results | Where-Object { -not $_.renderizado }).Count
Write-Host "`nResumen: $csvPath"
Write-Host "Archivos procesados: $totalCount; correctos: $okCount; con error: $errorCount"
