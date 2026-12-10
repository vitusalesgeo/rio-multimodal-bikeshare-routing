# 07/12: retomada de rodar_sens_redes.ps1, que parou em 04/12 20:20 (computador dormiu) na variante LTS 3, rodada R2 da ida.
# Só a etapa 5 (variantes completas; lotes existentes são reaproveitados) e, em seguida, a fase 2 (rodar_sens_pos.ps1).
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$log = Join-Path $root "$D/sens_redes.log"
$redes = @(@('ida', 'ac'), @('volta', 'acv'))
foreach ($v in @(@('base', 'bike_docas_vias_rapidas.csv'), @('lts3', 'bike_docas_lts3_vr.csv'), @('ebike16', 'bike_docas_ebike16_vr.csv'))) {
  foreach ($k in 'TEC','R1','R2','R3') {
    foreach ($p in $redes) {
      & $Rs @("$D/simular.R", '--threads=12', "--rede=rede_p3s_$($p[1])_com_exec", "--tp=$k", "--sentido=$($p[0])", "--bike=$($v[1])", "--saida=lotes_$($v[0])_$k") *>> $log
      Write-Output "$($v[0]) $k $($p[0]) exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm')"
    }
  }
}
Write-Output "FASE 1 OK $(Get-Date -Format 'dd HH:mm')"
powershell -NoProfile -ExecutionPolicy Bypass -File "$root/$D/rodar_sens_pos.ps1"
