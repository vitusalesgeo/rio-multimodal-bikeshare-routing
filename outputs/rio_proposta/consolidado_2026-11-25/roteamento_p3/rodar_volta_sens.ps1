# 30/11: sensibilidade à hora de saída na volta (casos_volta_sens.csv; rede jb com executivo, pedal sem vias rápidas).
# Todas as rodadas da fronteira (TEC, R1–R3, W10, W15): o C1 com teto de 30 min a pé pode existir só nas rodadas W/R (75 pares sem C1
# na TEC). Retomável: rodadas já gravadas são reaproveitadas.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
foreach ($k in 'TEC','R1','R2','R3','W10','W15') {
  & $RSCRIPT_EXE @("$D/simular.R", '--threads=8', '--rede=rede_p3s_jb_com_exec', "--tp=$k", '--sentido=volta', "--casos=$D/casos_volta_sens.csv", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_volta_sens_$k") *>> (Join-Path $root "$D/simular_volta_sens.log")
  Write-Output "SENS $k exit $LASTEXITCODE $(Get-Date -Format HH:mm)"
}
