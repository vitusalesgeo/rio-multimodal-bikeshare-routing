# 08/12 — CORREÇÃO das rodadas com grade calibrada pelo GPS (substitui rodar_gps.ps1 e rodar_gps_dias.ps1).
# Erro encontrado: as partidas de referência da ida (refs_TEC = última partida do C1 que chega à portaria até 08:00) dependem
# da grade, mas tinham sido copiadas da rede programada. Com ônibus mais lentos, parte dessas partidas já não chega até 08:00
# e a ida perdia C1/C2 artificialmente (pares de ida com C2: 2.490 na programada, 1.716 na GPS).
# Agora cada rede GPS recalcula as refs com o preparar.R (as matrizes de caminhada e pedal são copiadas e reaproveitadas).
# Nomes novos (nada é apagado nem movido): mediana = gpsm; dias = gdDD. Pastas antigas gps / gpsd03 ficam para a reciclagem.
# A volta não usa as refs (partida fixa 16:40); na mediana, os lotes da volta são copiados de rede_p3s_acv_gps_com_exec.
param([string[]]$Tags = @('gpsm','gd03','gd04','gd05','gd10','gd11','gd12','gd17','gd18','gd19'))
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$log = Join-Path $root "$D/gps_calibracao/rodar_gps_v2.log"
function Get-Livre { [math]::Round((Get-PSDrive C).Free / 1MB) }

foreach ($tag in $Tags) {
  if ((Get-Livre) -lt 1500) { Write-Output "PAROU antes de $tag : $(Get-Livre) MB livres"; exit 2 }
  if ($tag -eq 'gpsm') { $zip = "$D/gps_calibracao/gtfs_gps/rio_integrado_novembro_2026_conectores_gps.zip" }
  else { $zip = "$D/gps_calibracao/gtfs_gps_dia/202611$($tag.Substring(2,2))/rio_integrado_novembro_2026_conectores_gps.zip" }
  if (-not (Test-Path $zip)) { Write-Output "sem GTFS para $tag"; continue }
  Write-Output "=== $tag início $(Get-Date -Format 'dd HH:mm') livre $(Get-Livre) MB"
  $ac = "$D/rede_p3s_ac_$($tag)_com_exec"; $acv = "$D/rede_p3s_acv_$($tag)_com_exec"
  foreach ($r in 'ac', 'acv') {
    $src = "$D/rede_p3s_$($r)_com_exec"; $dst = "$D/rede_p3s_$($r)_$($tag)_com_exec"
    if (-not (Test-Path $dst)) { New-Item -ItemType Directory $dst | Out-Null }
    foreach ($f in 'rio.osm.pbf', 'mdt_fabdem.tif', 'bike_docas_vias_rapidas.csv', 'bike_docas.csv', 'caminhada_pre.csv', 'caminhada_pos.csv', 'caminhada_direta.csv') {
      if (-not (Test-Path "$dst/$f")) { Copy-Item "$src/$f" "$dst/$f" }
    }
    Copy-Item $zip "$dst/" -Force
  }
  # refs da ida recalculadas na grade GPS
  $env:P3_TP = 'TEC'
  & $Rs @("$D/preparar.R", "rede_p3s_ac_$($tag)_com_exec") *>> $log
  Write-Output "$tag refs exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm')"
  Remove-Item Env:P3_TP
  if (-not (Test-Path "$acv/refs_TEC")) { Copy-Item "$ac/refs_TEC" "$acv/refs_TEC" -Recurse }
  & $Rs @("$D/janela_c1_minutos.R", "rede_p3s_ac_$($tag)_com_exec", '45') *>> $log
  Write-Output "$tag janela exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm')"
  if (-not (Test-Path "$D/rede_p3s_$($tag)_com_exec")) { New-Item -ItemType Directory "$D/rede_p3s_$($tag)_com_exec" | Out-Null }
  Copy-Item "$ac/janela_c1_minutos_TEC.csv" "$D/rede_p3s_$($tag)_com_exec/" -Force
  foreach ($k in 'TEC', 'R1', 'R2', 'R3') {
    & $Rs @("$D/simular.R", '--threads=12', "--rede=rede_p3s_ac_$($tag)_com_exec", "--tp=$k", '--sentido=ida', '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_base_$k") *>> $log
    Write-Output "$tag $k ida exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm') livre $(Get-Livre) MB"
    if ($tag -eq 'gpsm' -and -not (Test-Path "$acv/lotes_base_$k")) {
      Copy-Item "$D/rede_p3s_acv_gps_com_exec/lotes_base_$k" "$acv/lotes_base_$k" -Recurse; Write-Output "$tag $k volta copiada da rodada gps"
    } else {
      & $Rs @("$D/simular.R", '--threads=12', "--rede=rede_p3s_acv_$($tag)_com_exec", "--tp=$k", '--sentido=volta', '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_base_$k") *>> $log
      Write-Output "$tag $k volta exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm')"
    }
  }
  $env:P3_REDE = "rede_p3s_$($tag)_com_exec"; $env:P3_AC = '1'; $env:P3_VAR = 'base'
  python -X utf8 "$D/pos_processar.py" pontes *>> $log; Write-Output "$tag pontes exit $LASTEXITCODE"
  & $Rs "$D/pontes_caminhada.R" "_$($tag)_com_exec_basico" *>> $log; Write-Output "$tag caminhada exit $LASTEXITCODE"
  python -X utf8 "$D/pos_processar.py" final tarifas *>> $log; Write-Output "$tag final exit $LASTEXITCODE"
  Remove-Item Env:P3_REDE, Env:P3_AC, Env:P3_VAR
  Write-Output "=== $tag OK $(Get-Date -Format 'dd HH:mm')"
}
Write-Output "V2 OK $(Get-Date -Format 'dd HH:mm')"
