# 02/12: cenário observacional de e-bike (16 km/h): matriz de pedal e roteamento completo (TEC e R1–R3, como as variantes LTS 3 e
# básico), rede com executivo. Retomável. Pós-processamento: P3_VAR=ebike16 (comparar com P3_BASICO=1).
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
if (-not (Test-Path "$D/rede_p3s_com_exec/bike_docas_ebike16.csv")) { & $Rs "$D/bike_docas_ebike.R" 16 *> (Join-Path $root "$D/bike_docas_ebike.log"); Write-Output "matriz exit $LASTEXITCODE" }
foreach ($k in 'TEC','R1','R2','R3') {
  & $Rs @("$D/simular.R", '--threads=8', '--rede=rede_p3s_com_exec', "--tp=$k", '--bike=bike_docas_ebike16.csv', "--saida=lotes_ebike16_$k") *>> (Join-Path $root "$D/simular_ebike16.log")
  Write-Output "EBIKE $k exit $LASTEXITCODE $(Get-Date -Format HH:mm)"
}
