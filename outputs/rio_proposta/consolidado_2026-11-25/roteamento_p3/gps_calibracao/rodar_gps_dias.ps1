# 08/12 (victor: "vamos seguir com essas calibrações necessárias. temos como teto o dia 15"): variabilidade dia a dia.
# Para cada dia útil com GTFS em gtfs_gps_dia/<AAAAMMDD> (05_gtfs_por_dia.py), repete o rodar_gps.ps1:
#   redes rede_p3s_ac_gpsdDD_com_exec / rede_p3s_acv_gpsdDD_com_exec, janela do C1, TEC e R1–R3 nos dois sentidos,
#   pós-processamento P3_VAR=base → tabelas com sufixo _gpsdDD_com_exec_basico.
# Não apaga nada. Para se o disco tiver menos de 1,5 GB livre antes de começar um dia.
param([string[]]$Dias = @('20261103','20261104','20261105','20261110','20261111','20261112','20261117','20261118','20261119'))
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$log = Join-Path $root "$D/gps_calibracao/rodar_gps_dias.log"
function Get-Livre { [math]::Round((Get-PSDrive C).Free / 1MB) }

foreach ($dia in $Dias) {
  $tag = "gpsd$($dia.Substring(6,2))"
  if ((Get-Livre) -lt 1500) { Write-Output "PAROU antes de $dia : $(Get-Livre) MB livres"; exit 2 }
  $zip = "$D/gps_calibracao/gtfs_gps_dia/$dia/rio_integrado_novembro_2026_conectores_gps.zip"
  if (-not (Test-Path $zip)) { Write-Output "sem GTFS para $dia"; continue }
  Write-Output "=== $dia ($tag) início $(Get-Date -Format 'dd HH:mm') livre $(Get-Livre) MB"
  foreach ($r in 'ac', 'acv') {
    $src = "$D/rede_p3s_$($r)_com_exec"; $dst = "$D/rede_p3s_$($r)_$($tag)_com_exec"
    if (-not (Test-Path $dst)) { New-Item -ItemType Directory $dst | Out-Null }
    foreach ($f in 'rio.osm.pbf', 'mdt_fabdem.tif', 'bike_docas_vias_rapidas.csv', 'bike_docas.csv', 'caminhada_pre.csv', 'caminhada_pos.csv', 'caminhada_direta.csv') {
      if (-not (Test-Path "$dst/$f")) { Copy-Item "$src/$f" "$dst/$f" }
    }
    if (-not (Test-Path "$dst/refs_TEC")) { Copy-Item "$src/refs_TEC" "$dst/refs_TEC" -Recurse }
    Copy-Item $zip "$dst/" -Force
  }
  & $Rs @("$D/janela_c1_minutos.R", "rede_p3s_ac_$($tag)_com_exec", '45') *>> $log
  Write-Output "$dia janela exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm')"
  if (-not (Test-Path "$D/rede_p3s_$($tag)_com_exec")) { New-Item -ItemType Directory "$D/rede_p3s_$($tag)_com_exec" | Out-Null }
  Copy-Item "$D/rede_p3s_ac_$($tag)_com_exec/janela_c1_minutos_TEC.csv" "$D/rede_p3s_$($tag)_com_exec/" -Force
  foreach ($k in 'TEC', 'R1', 'R2', 'R3') {
    foreach ($p in @(@('ida', 'ac'), @('volta', 'acv'))) {
      & $Rs @("$D/simular.R", '--threads=12', "--rede=rede_p3s_$($p[1])_$($tag)_com_exec", "--tp=$k", "--sentido=$($p[0])", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_base_$k") *>> $log
      Write-Output "$dia $k $($p[0]) exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm') livre $(Get-Livre) MB"
    }
  }
  $env:P3_REDE = "rede_p3s_$($tag)_com_exec"; $env:P3_AC = '1'; $env:P3_VAR = 'base'
  python -X utf8 "$D/pos_processar.py" pontes *>> $log; Write-Output "$dia pontes exit $LASTEXITCODE"
  & $Rs "$D/pontes_caminhada.R" "_$($tag)_com_exec_basico" *>> $log; Write-Output "$dia caminhada exit $LASTEXITCODE"
  python -X utf8 "$D/pos_processar.py" final tarifas *>> $log; Write-Output "$dia final exit $LASTEXITCODE"
  Remove-Item Env:P3_REDE, Env:P3_AC, Env:P3_VAR
  Write-Output "=== $dia OK $(Get-Date -Format 'dd HH:mm')"
}
Write-Output "DIAS OK $(Get-Date -Format 'dd HH:mm')"
