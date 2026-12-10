# 30/11: refaz os pares O-D afetados pela proibição de bike em vias rápidas (todas as rodadas), depois pós-processa tudo.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
if (-not (Test-Path "$D/casos_vias_rapidas.csv")) { & $Rs "$D/bike_docas_vias_rapidas.R" *> (Join-Path $root "$D/bike_docas_vias_rapidas.log"); Write-Output "delta exit $LASTEXITCODE"; & python "$D/vias_rapidas_casos.py" }
foreach ($k in 'TEC','R1','R2','R3','W10','W15') {
  & $Rs @("$D/simular.R", '--threads=8', "--tp=$k", "--casos=$D/casos_vias_rapidas.csv", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_vr_$k") *>> (Join-Path $root "$D/simular_vr_$k.log")
  if ($LASTEXITCODE -ne 0) { Write-Output "FALHOU $k"; exit 1 }
  Write-Output "OK $k $(Get-Date -Format HH:mm)"
}
$env:P3_REDE = 'rede_p3s_com_exec'
& python "$D/pos_processar.py" pontes *>> (Join-Path $root "$D/pos_vr.log"); & $Rs "$D/pontes_caminhada.R" *>> (Join-Path $root "$D/pos_vr.log")
$env:P3_REDE = 'rede_p3s_sem_exec'
& python "$D/pos_processar.py" pontes *>> (Join-Path $root "$D/pos_vr.log"); & $Rs "$D/pontes_caminhada.R" '_sem_exec' *>> (Join-Path $root "$D/pos_vr.log")
powershell -NoProfile -ExecutionPolicy Bypass -File "$root\$D\rodar_pos_30nov.ps1"
Write-Output "VIAS_RAPIDAS OK $(Get-Date -Format HH:mm)"