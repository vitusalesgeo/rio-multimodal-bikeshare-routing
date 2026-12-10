# 30/11: sensibilidade à disponibilidade da bike — perfis BSS_60_60 e BSS_120_30 nos pares com ganho confirmado
# (casos_perfis_bss.csv), todas as rodadas da fronteira, rede jb com executivo, pedal sem vias rápidas. Retomável.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
foreach ($k in 'TEC','R1','R2','R3','W10','W15') {
  & $RSCRIPT_EXE @("$D/simular.R", '--threads=8', '--rede=rede_p3s_jb_com_exec', "--tp=$k", '--perfis=BSS_30_30,BSS_60_60,BSS_120_30', "--casos=$D/casos_perfis_bss.csv", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_perfis_$k") *>> (Join-Path $root "$D/simular_perfis.log")
  Write-Output "PERFIS $k exit $LASTEXITCODE $(Get-Date -Format HH:mm)"
}
