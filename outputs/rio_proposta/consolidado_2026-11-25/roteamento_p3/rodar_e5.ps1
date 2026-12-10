# 08/12 — sensibilidade ao limite de embarques: C1 e C2 com até 5 embarques (tp E5 = 20 min a pé por trecho, 5 embarques),
# na mesma rede da comparação básica (ac = ida, acv = volta; bike_docas_vias_rapidas). Espera a fila GPS v2 terminar.
# Aprovado por victor em 08/12 ("pode seguir"). Saída: lotes_base_E5 em rede_p3s_ac_com_exec e rede_p3s_acv_com_exec.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$gl = "$D/gps_calibracao/rodar_gps_v2.log"
$log = "$D/rodar_e5.log"
# v3 (08/12): chamado em sequência pelo rodar_gps_v3.ps1, sem espera
"E5 início $(Get-Date -Format 'dd HH:mm')" | Out-File $log -Append -Encoding utf8
& $Rs @("$D/simular.R", '--threads=12', '--rede=rede_p3s_ac_com_exec', '--tp=E5', '--sentido=ida', '--bike=bike_docas_vias_rapidas.csv', '--saida=lotes_base_E5') *>> $log
"E5 ida exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm')" | Out-File $log -Append -Encoding utf8
& $Rs @("$D/simular.R", '--threads=12', '--rede=rede_p3s_acv_com_exec', '--tp=E5', '--sentido=volta', '--bike=bike_docas_vias_rapidas.csv', '--saida=lotes_base_E5') *>> $log
"E5 volta exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm')" | Out-File $log -Append -Encoding utf8
"E5 OK" | Out-File $log -Append -Encoding utf8
