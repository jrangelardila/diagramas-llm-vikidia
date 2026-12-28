param(
  [string[]]$Models = @('qwen3:4b-instruct-2507-q4_K_M','qwen3:8b-q4_K_M','gemma4:e2b-it-q4_K_M','phi4-mini:3.8b-q4_K_M','llama3.1:8b-instruct-q4_K_M','mistral:7b-instruct-v0.3-q4_K_M'),
  [string]$Resume
)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$py=if (Get-Command py -ErrorAction SilentlyContinue) {'py'} elseif (Get-Command python -ErrorAction SilentlyContinue) {'python'} else {throw 'Instala Python 3.10+ y reinicia PowerShell.'}
$prefix=if ($py -eq 'py') {@('-3')} else {@()}
$corpus=Join-Path $PSScriptRoot 'inputs\corpus_eso_v2.json'
$c=Get-Content -Raw -LiteralPath $corpus | ConvertFrom-Json
$eval=@($c.textos | Where-Object conjunto -eq 'evaluacion')
$combos=($eval | ForEach-Object { @($_.diagramas_esperados).Count } | Measure-Object -Sum).Sum
$total=$combos*$Models.Count*3
if ($Models.Count -eq 6 -and ($eval.Count -ne 120 -or $combos -ne 196 -or $total -ne 3528)) { throw "El diseño no coincide: textos=$($eval.Count), pares=$combos, casos=$total." }
Write-Host "Se van a procesar $($eval.Count) textos, $combos combinaciones texto-tipo y $total generaciones." -ForegroundColor Yellow
Write-Host 'La corrida puede durar muchas horas. Cada caso hace dos generaciones y puede añadir hasta dos reparaciones.'
$confirm=Read-Host 'Escribe EJECUTAR para continuar'
if ($confirm -cne 'EJECUTAR') { Write-Host 'Corrida cancelada; no se generó ningún resultado.'; exit 0 }
$args=@('.\work\automatizar_experimento_tfm.py','--corpus',$corpus,'--output','.\resultados','--models') + $Models
if ($Resume) { $args += @('--resume',$Resume) }
& $py @prefix @args
if ($LASTEXITCODE -ne 0) { throw "La corrida terminó con código $LASTEXITCODE" }

