# 08/12 — sensibilidade em degraus (pedido de victor: "mais flexível a mais embarques os trajetos mais longos"):
# todos os pares com até 5 embarques (rodar_e5.ps1) e, nos pares cujo C1 de referência passa de 90 min (casos_e6_acima90min.csv,
# 2.276 pares-sentido), até 6 embarques. Mesma regra para C1 e C2; nada por grupo E1–E3. Espera o "E5 OK" do rodar_e5.log.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$e5 = "$D/rodar_e5.log"; $log = "$D/rodar_e6.log"
while (-not ((Test-Path $e5) -and (Select-String -Path $e5 -Pattern '^E5 OK' -Quiet))) { Start-Sleep -Seconds 600 }
"E6 início $(Get-Date -Format 'dd HH:mm')" | Out-File $log -Append -Encoding utf8
& $Rs @("$D/simular.R", '--threads=12', '--rede=rede_p3s_ac_com_exec', '--tp=E6', '--sentido=ida', '--bike=bike_docas_vias_rapidas.csv', '--saida=lotes_base_E6', "--casos=$D/casos_e6_acima90min.csv") *>> $log
"E6 ida exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm')" | Out-File $log -Append -Encoding utf8
& $Rs @("$D/simular.R", '--threads=12', '--rede=rede_p3s_acv_com_exec', '--tp=E6', '--sentido=volta', '--bike=bike_docas_vias_rapidas.csv', '--saida=lotes_base_E6', "--casos=$D/casos_e6_acima90min.csv") *>> $log
"E6 volta exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm')" | Out-File $log -Append -Encoding utf8
"E6 OK" | Out-File $log -Append -Encoding utf8
