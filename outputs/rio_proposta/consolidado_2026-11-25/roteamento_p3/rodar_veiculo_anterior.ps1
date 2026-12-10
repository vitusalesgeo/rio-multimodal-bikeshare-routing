# 02/12: ganhos de "veículo anterior" com saída a cada minuto (16:30–16:50), todas as rodadas da fronteira, rede jb, pedal sem vias rápidas.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
foreach ($k in 'TEC','R1','R2','R3','W10','W15') {
  & $RSCRIPT_EXE @("$D/simular.R", '--threads=8', '--rede=rede_p3s_jb_com_exec', "--tp=$k", '--sentido=volta', "--casos=$D/casos_veiculo_anterior.csv", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_veic_ant_$k") *>> (Join-Path $root "$D/simular_veic_ant.log")
  Write-Output "VEIC $k exit $LASTEXITCODE $(Get-Date -Format HH:mm)"
}
