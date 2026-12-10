# 30/11: refaz os pares O-D afetados pelo Pasmado com "desmonta e empurra" (+2 min no pedal) em todas as rodadas; depois pós-processa.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
foreach ($k in 'TEC','R1','R2','R3','W10','W15') {
  & $Rs @("$D/simular.R", '--threads=8', "--tp=$k", "--casos=$D/casos_pasmado.csv", '--bike=bike_docas_pasmado_desmonta.csv', "--saida=lotes_pasm_$k") *>> (Join-Path $root "$D/simular_pasm_$k.log")
  if ($LASTEXITCODE -ne 0) { Write-Output "FALHOU $k"; exit 1 }
  Write-Output "OK $k $(Get-Date -Format HH:mm)"
}
$env:P3_REDE = 'rede_p3s_com_exec'
$log = Join-Path $root "$D/pos_pasm.log"
& python "$D/pos_processar.py" pontes *>> $log; & $Rs "$D/pontes_caminhada.R" *>> $log
powershell -NoProfile -ExecutionPolicy Bypass -File "$root\$D\rodar_pos_30nov.ps1"
Write-Output "PASMADO OK $(Get-Date -Format HH:mm)"
