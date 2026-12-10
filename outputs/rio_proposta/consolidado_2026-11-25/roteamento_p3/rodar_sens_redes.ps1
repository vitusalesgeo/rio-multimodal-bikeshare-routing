# 04/12 (victor aprovou: "refazer as rodadas de sensibilidade nas redes novas, regenerar as figuras e fechar esses números").
# Fase 1 (rodadas). Ida na rede rede_p3s_ac_<com|sem>_exec, volta na rede_p3s_acv_<com|sem>_exec. Retomável: lotes existentes são reaproveitados.
#   1. correções: lotes_acrf_<k> (122 pares da ida com o deslocamento da ref_final) e lotes_acx0_<k> (17 pares sem executivo, deslocamento 0)
#   2. pós-processamento completo (rodar_pos_acesso.ps1) → banco novo
#   3. listas dos testes a partir do banco novo e rodadas: perfis BSS, saída da volta (±10 min), veículo anterior (minuto a minuto)
#   4. matrizes de pedal das variantes nas redes ac/acv (LTS 3 e e-bike 16 km/h, já com as vias rápidas)
#   5. rodadas completas TEC e R1–R3 das variantes: básico (lotes_base_<k>), LTS 3 (lotes_lts3_<k>), e-bike (lotes_ebike16_<k>)
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$T = '--threads=12'
$log = Join-Path $root "$D/sens_redes.log"
function Get-Livre { [math]::Round((Get-PSDrive C).Free / 1MB) }
function Test-Disco { if ((Get-Livre) -lt 250) { Write-Output "PAROU: menos de 250 MB livres no disco C: ($(Get-Livre) MB) $(Get-Date -Format 'dd HH:mm')"; exit 2 } }
function Invoke-Sim($rotulo, $argumentos) {
  Test-Disco
  & $Rs (@("$D/simular.R", $T) + $argumentos) *>> $log
  Write-Output "$rotulo exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm') livre $(Get-Livre) MB"
}
function Get-Linhas($f) { if (Test-Path $f) { (Get-Content $f | Measure-Object -Line).Lines - 1 } else { 0 } }
$K6 = 'TEC','R1','R2','R3','W10','W15'
$K4 = 'TEC','R1','R2','R3'
$redes = @(@('ida', 'ac'), @('volta', 'acv'))
$gig = @('--rede=rede_p3s_gigoia_com_exec', "--amostra=$D/amostra_cenarios_cnefe_2026-11-25_gigoia.csv", '--refs_parcial=1')

# 1. correções
foreach ($k in $K6) { Invoke-Sim "acrf $k" @('--rede=rede_p3s_ac_com_exec', "--tp=$k", '--sentido=ida', "--casos=$D/casos_acesso_rf.csv", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_acrf_$k") }
foreach ($k in $K4) { Invoke-Sim "acx0 $k" @('--rede=rede_p3s_ac_sem_exec', "--tp=$k", '--sentido=ida', "--casos=$D/casos_acesso_sem_extra0.csv", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_acx0_$k") }

# 2. pós-processamento (com e sem executivo) → banco com as correções
powershell -NoProfile -ExecutionPolicy Bypass -File "$root/$D/rodar_pos_acesso.ps1"

# 3. testes de sensibilidade sobre os ganhos confirmados do banco novo
foreach ($s in 'perfis_bss_casos.py', 'volta_sens_casos.py', 'veiculo_anterior_casos.py') { python -X utf8 "$D/$s" *>> $log; Write-Output "$s exit $LASTEXITCODE" }
python -X utf8 "$D/sens_casos.py" listas
foreach ($k in $K6) {
  foreach ($p in $redes) {
    $c = "$D/casos_perfis_bss_$($p[0]).csv"
    if ((Get-Linhas $c) -gt 0) { Invoke-Sim "perfis $k $($p[0])" @("--rede=rede_p3s_$($p[1])_com_exec", "--tp=$k", "--sentido=$($p[0])", '--perfis=BSS_30_30,BSS_60_60,BSS_120_30', "--casos=$c", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_perfis_$k") }
  }
  if ((Get-Linhas "$D/casos_perfis_bss_gigoia.csv") -gt 0) { Invoke-Sim "perfis gigoia $k" (@("--tp=$k", '--perfis=BSS_30_30,BSS_60_60,BSS_120_30', "--casos=$D/casos_perfis_bss_gigoia.csv", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_perfis_g2_$k") + $gig) }
}
foreach ($k in $K6) {
  Invoke-Sim "volta_sens $k" @('--rede=rede_p3s_acv_com_exec', "--tp=$k", '--sentido=volta', "--casos=$D/casos_volta_sens_volta.csv", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_volta_sens_$k")
  if ((Get-Linhas "$D/casos_volta_sens_gigoia.csv") -gt 0) { Invoke-Sim "volta_sens gigoia $k" (@("--tp=$k", '--sentido=volta', "--casos=$D/casos_volta_sens_gigoia.csv", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_volta_sens_g2_$k") + $gig) }
}
foreach ($k in $K6) {
  Invoke-Sim "veic_ant $k" @('--rede=rede_p3s_acv_com_exec', "--tp=$k", '--sentido=volta', "--casos=$D/casos_veiculo_anterior_volta.csv", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_veic_ant_$k")
  if ((Get-Linhas "$D/casos_veiculo_anterior_gigoia.csv") -gt 0) { Invoke-Sim "veic_ant gigoia $k" (@("--tp=$k", '--sentido=volta', "--casos=$D/casos_veiculo_anterior_gigoia.csv", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_veic_ant_g2_$k") + $gig) }
}

# 4. matrizes das variantes
foreach ($p in $redes) {
  $rede = "rede_p3s_$($p[1])_com_exec"; $env:P3_REDE = $rede
  if (-not (Test-Path "$D/$rede/bike_docas_lts3.csv")) { & $Rs "$D/bike_docas_lts.R" 3 *>> $log; Write-Output "lts3 $rede exit $LASTEXITCODE" }
  if (-not (Test-Path "$D/$rede/bike_docas_ebike16.csv")) { & $Rs "$D/bike_docas_ebike.R" 16 *>> $log; Write-Output "ebike16 $rede exit $LASTEXITCODE" }
  python -X utf8 "$D/sens_matrizes.py" $rede
}
Remove-Item Env:P3_REDE

# 5. rodadas completas das variantes (todos os pares, sem ref_final, como as variantes anteriores)
foreach ($v in @(@('base', 'bike_docas_vias_rapidas.csv'), @('lts3', 'bike_docas_lts3_vr.csv'), @('ebike16', 'bike_docas_ebike16_vr.csv'))) {
  foreach ($k in $K4) {
    foreach ($p in $redes) { Invoke-Sim "$($v[0]) $k $($p[0])" @("--rede=rede_p3s_$($p[1])_com_exec", "--tp=$k", "--sentido=$($p[0])", "--bike=$($v[1])", "--saida=lotes_$($v[0])_$k") }
  }
}
Write-Output "SENS REDES FASE 1 OK $(Get-Date -Format 'dd HH:mm')"
