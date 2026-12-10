# 30/11 (victor): Jardim Botânico fechado. Refaz, na rede sem as trilhas internas do parque, os pares O-D das residências próximas
# (casos_jardim_botanico.csv), com o pedal sem vias rápidas: com executivo (todas as rodadas + janela do C1) e sem executivo (TEC, R1–R3).
# Retomável (lotes existentes são reaproveitados). Depois roda o pós-processamento completo.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$J = "$D/rede_p3s_jb_com_exec"; $S = "$D/rede_p3s_jb_sem_exec"
foreach ($k in 'TEC','R1','R2','R3','W10','W15') {
  & $Rs @("$D/simular.R", '--threads=8', '--rede=rede_p3s_jb_com_exec', "--tp=$k", "--casos=$D/casos_jardim_botanico.csv", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_jb_$k") *>> (Join-Path $root "$D/simular_jb_$k.log")
  if ($LASTEXITCODE -ne 0) { Write-Output "FALHOU $k"; exit 1 }
  Write-Output "OK $k $(Get-Date -Format HH:mm)"
}
& $Rs @("$D/janela_c1_minutos.R", 'rede_p3s_jb_com_exec', '45', "$D/casos_jardim_botanico.csv") *> (Join-Path $root "$D/janela_jb.log")
Write-Output "janela exit $LASTEXITCODE $(Get-Date -Format HH:mm)"
# sem executivo: mesma malha viária, GTFS sem executivo; caminhadas iguais às da rede jb com executivo
if (-not (Test-Path $S)) {
  New-Item -ItemType Directory $S | Out-Null
  Copy-Item "$J/rio.osm.pbf", "$J/mdt_fabdem.tif", "$J/caminhada_pre.csv", "$J/caminhada_pos.csv", "$J/caminhada_direta.csv", "$J/bike_docas_vias_rapidas.csv" $S
  Copy-Item "$D/rede_p3s_sem_exec/rio_integrado_novembro_2026_sem_exec_conectores.zip", "$D/rede_p3s_sem_exec/bike_docas.csv" $S
  Copy-Item "$D/rede_p3s_sem_exec/refs_TEC" $S -Recurse
}
foreach ($k in 'TEC','R1','R2','R3') {
  & $Rs @("$D/simular.R", '--threads=8', '--rede=rede_p3s_jb_sem_exec', "--tp=$k", "--casos=$D/casos_jardim_botanico.csv", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_jb_$k") *>> (Join-Path $root "$D/simular_jb_sem_$k.log")
  if ($LASTEXITCODE -ne 0) { Write-Output "FALHOU sem $k"; exit 1 }
  Write-Output "OK sem $k $(Get-Date -Format HH:mm)"
}
Write-Output "JB RODADAS OK $(Get-Date -Format HH:mm)"
