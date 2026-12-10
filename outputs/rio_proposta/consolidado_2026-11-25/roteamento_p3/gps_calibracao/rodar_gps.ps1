# 07/12 (victor: "faça isso"): cenário de SENSIBILIDADE com o GTFS calibrado pelas viagens válidas da SMTR (gps_calibracao/03_gtfs_calibrado.py).
# A base do artigo continua sendo a oferta programada. Comparação justa com a variante básica (_basico: TEC + R1–R3, sem W e sem ref_final).
#   1. redes novas rede_p3s_ac_gps_com_exec (ida) e rede_p3s_acv_gps_com_exec (volta): mesma malha (pbf/MDT) das redes ac/acv, GTFS calibrado;
#      partidas de referência (refs_TEC), caminhadas e pedal (bike_docas_vias_rapidas.csv) copiados das redes ac/acv (não dependem do GTFS)
#   2. janela do C1 (todos os minutos, 45 min) na rede ac_gps → rede_p3s_gps_com_exec/janela_c1_minutos_TEC.csv
#   3. rodadas TEC e R1–R3 (lotes_base_<k>) nas duas redes
#   4. pós-processamento P3_REDE=rede_p3s_gps_com_exec P3_AC=1 P3_VAR=base → tabelas com o sufixo _gps_com_exec_basico
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$log = Join-Path $root "$D/gps_calibracao/rodar_gps.log"
$zip = "$D/gps_calibracao/gtfs_gps/rio_integrado_novembro_2026_conectores_gps.zip"
function Get-Livre { [math]::Round((Get-PSDrive C).Free / 1MB) }
function Test-Disco { if ((Get-Livre) -lt 400) { Write-Output "PAROU: menos de 400 MB livres no disco C: ($(Get-Livre) MB) $(Get-Date -Format 'dd HH:mm')"; exit 2 } }

# 1. redes
foreach ($r in 'ac', 'acv') {
  $src = "$D/rede_p3s_$($r)_com_exec"; $dst = "$D/rede_p3s_$($r)_gps_com_exec"
  if (-not (Test-Path $dst)) { New-Item -ItemType Directory $dst | Out-Null }
  foreach ($f in 'rio.osm.pbf', 'mdt_fabdem.tif', 'bike_docas_vias_rapidas.csv', 'bike_docas.csv', 'caminhada_pre.csv', 'caminhada_pos.csv', 'caminhada_direta.csv') {
    if (-not (Test-Path "$dst/$f")) { Copy-Item "$src/$f" "$dst/$f" }
  }
  if (-not (Test-Path "$dst/refs_TEC")) { Copy-Item "$src/refs_TEC" "$dst/refs_TEC" -Recurse }
  if (-not (Test-Path "$dst/rio_integrado_novembro_2026_conectores_gps.zip")) { Copy-Item $zip "$dst/" }
  Write-Output "rede $r pronta, livre $(Get-Livre) MB"
}

# 2. janela do C1 (ida)
Test-Disco
& $Rs @("$D/janela_c1_minutos.R", 'rede_p3s_ac_gps_com_exec', '45') *>> $log
Write-Output "janela exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm') livre $(Get-Livre) MB"
if (-not (Test-Path "$D/rede_p3s_gps_com_exec")) { New-Item -ItemType Directory "$D/rede_p3s_gps_com_exec" | Out-Null }
Copy-Item "$D/rede_p3s_ac_gps_com_exec/janela_c1_minutos_TEC.csv" "$D/rede_p3s_gps_com_exec/" -Force

# 3. rodadas
foreach ($k in 'TEC', 'R1', 'R2', 'R3') {
  foreach ($p in @(@('ida', 'ac'), @('volta', 'acv'))) {
    Test-Disco
    & $Rs @("$D/simular.R", '--threads=12', "--rede=rede_p3s_$($p[1])_gps_com_exec", "--tp=$k", "--sentido=$($p[0])", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_base_$k") *>> $log
    Write-Output "gps $k $($p[0]) exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm') livre $(Get-Livre) MB"
  }
}

# 4. pós-processamento
$env:P3_REDE = 'rede_p3s_gps_com_exec'; $env:P3_AC = '1'; $env:P3_VAR = 'base'
python -X utf8 "$D/pos_processar.py" pontes *>> $log; Write-Output "pontes exit $LASTEXITCODE"
& $Rs "$D/pontes_caminhada.R" '_gps_com_exec_basico' *>> $log; Write-Output "caminhada exit $LASTEXITCODE"
python -X utf8 "$D/pos_processar.py" final tarifas *>> $log; Write-Output "final exit $LASTEXITCODE"
Remove-Item Env:P3_REDE, Env:P3_AC, Env:P3_VAR
Write-Output "GPS OK $(Get-Date -Format 'dd HH:mm')"
