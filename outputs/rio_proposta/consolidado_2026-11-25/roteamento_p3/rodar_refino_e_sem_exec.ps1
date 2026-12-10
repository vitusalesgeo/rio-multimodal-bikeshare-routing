# Retomada (27/11): refino da última partida do C2 e contrafactual sem executivo (as etapas anteriores já terminaram).
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$T = '--threads=8'
function Invoke-Etapa($nome, $argumentos) {
  $log = Join-Path $root "$D/$nome.log"
  & $Rs @argumentos *>> $log
  if ($LASTEXITCODE -ne 0) { Write-Output "FALHOU $nome exit $LASTEXITCODE"; exit 1 }
  Write-Output "OK $nome $(Get-Date -Format HH:mm)"
}
& python "$D/partidas_casos.py" refino *>> (Join-Path $root "$D/partidas_casos.log"); Write-Output "py refino exit $LASTEXITCODE"
if ($LASTEXITCODE -ne 0) { exit 1 }
Invoke-Etapa 'simular_ida_refino_TEC' @("$D/simular.R", $T, '--tp=TEC', '--sentido=ida', "--casos=$D/casos_refino_c2.csv", '--saida=lotes_ida_refino_TEC')
Write-Output "PARTIDAS OK $(Get-Date -Format HH:mm)"
$env:P3_TP = 'TEC'
Invoke-Etapa 'preparar_sem_exec' @("$D/preparar.R", 'rede_p3s_sem_exec')
foreach ($k in 'TEC','R1','R2','R3') { Invoke-Etapa "simular_sem_exec_$k" @("$D/simular.R", $T, '--rede=rede_p3s_sem_exec', "--tp=$k") }
Write-Output "SEM_EXEC OK $(Get-Date -Format HH:mm)"
