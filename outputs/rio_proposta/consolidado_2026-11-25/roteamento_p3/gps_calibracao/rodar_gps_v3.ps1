# 08/12 (v3) â€” circulares 107/167/869 compatibilizadas (03b/05b, pastas gtfs_gps_v2 e gtfs_gps_dia_v2); tags g2m e g2dDD;
# no fim roda as sensibilidades de 5 e 6 embarques (antes rodar_e5.ps1 / rodar_e6.ps1). Aprovado por victor em 08/12 ("pode").
# Texto da v2 abaixo.
# 08/12 â€” CORREÃ‡ÃƒO das rodadas com grade calibrada pelo GPS (substitui rodar_gps.ps1 e rodar_gps_dias.ps1).
# Erro encontrado: as partidas de referÃªncia da ida (refs_TEC = Ãºltima partida do C1 que chega Ã  portaria atÃ© 08:00) dependem
# da grade, mas tinham sido copiadas da rede programada. Com Ã´nibus mais lentos, parte dessas partidas jÃ¡ nÃ£o chega atÃ© 08:00
# e a ida perdia C1/C2 artificialmente (pares de ida com C2: 2.490 na programada, 1.716 na GPS).
# Agora cada rede GPS recalcula as refs com o preparar.R (as matrizes de caminhada e pedal sÃ£o copiadas e reaproveitadas).
# Nomes novos (nada Ã© apagado nem movido): mediana = gpsm; dias = gdDD. Pastas antigas gps / gpsd03 ficam para a reciclagem.
# A volta nÃ£o usa as refs (partida fixa 16:40); na mediana, os lotes da volta sÃ£o copiados de rede_p3s_acv_gps_com_exec.
param([string[]]$Tags = @('g2m','g2d03','g2d04','g2d05','g2d10','g2d11','g2d12','g2d17','g2d18','g2d19'))
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$log = Join-Path $root "$D/gps_calibracao/rodar_gps_v3.log"
function Get-Livre { [math]::Round((Get-PSDrive C).Free / 1MB) }

foreach ($tag in $Tags) {
  # 09/12: o r5r deixa ~240 MB de GTFS temporário por rede (TEMP\gtfs*); limpa antes de cada grade
  Get-ChildItem $env:TEMP -Directory -Filter 'gtfs*' -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
  if ((Get-Livre) -lt 2000) { Write-Output "PAROU antes de $tag : $(Get-Livre) MB livres"; exit 2 }
  $commitLivre = [math]::Round((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory / 1KB)
  if ($commitLivre -lt 9000) { Write-Output "PAROU antes de $tag : só $commitLivre MB de memória virtual livre (fechar programas)"; exit 4 }
  if ($tag -eq 'g2m') { $zip = "$D/gps_calibracao/gtfs_gps_v2/rio_integrado_novembro_2026_conectores_gps.zip" }
  else { $zip = "$D/gps_calibracao/gtfs_gps_dia_v2/202611$($tag.Substring(3,2))/rio_integrado_novembro_2026_conectores_gps.zip" }
  if (-not (Test-Path $zip)) { Write-Output "sem GTFS para $tag"; continue }
  Write-Output "=== $tag inÃ­cio $(Get-Date -Format 'dd HH:mm') livre $(Get-Livre) MB"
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
  $refsExit = $LASTEXITCODE
  Write-Output "$tag refs exit $refsExit $(Get-Date -Format 'dd HH:mm')"
  Remove-Item Env:P3_TP
  # 09/12: g2d04 falhou aqui (Java sem memória: arquivo de paginação não cresce com disco cheio) e o resto rodou em falso
  if ($refsExit -ne 0) { Write-Output "FALHOU refs em $tag (ver log; memória/disco) livre $(Get-Livre) MB"; exit 3 }
  # 09/12: copia sempre (uma pasta vazia de rodada falhada fazia a volta abortar)
  if (-not (Test-Path "$acv/refs_TEC")) { New-Item -ItemType Directory "$acv/refs_TEC" | Out-Null }
  Copy-Item "$ac/refs_TEC/*" "$acv/refs_TEC/" -Force
  & $Rs @("$D/janela_c1_minutos.R", "rede_p3s_ac_$($tag)_com_exec", '45') *>> $log
  Write-Output "$tag janela exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm')"
  if (-not (Test-Path "$D/rede_p3s_$($tag)_com_exec")) { New-Item -ItemType Directory "$D/rede_p3s_$($tag)_com_exec" | Out-Null }
  Copy-Item "$ac/janela_c1_minutos_TEC.csv" "$D/rede_p3s_$($tag)_com_exec/" -Force
  foreach ($k in 'TEC', 'R1', 'R2', 'R3') {
    & $Rs @("$D/simular.R", '--threads=12', "--rede=rede_p3s_ac_$($tag)_com_exec", "--tp=$k", '--sentido=ida', '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_base_$k") *>> $log
    Write-Output "$tag $k ida exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm') livre $(Get-Livre) MB"
    if ($false) {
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
Write-Output "V3 GPS OK $(Get-Date -Format 'dd HH:mm')"
& powershell -NoProfile -ExecutionPolicy Bypass -File "$D/rodar_e5.ps1"
& powershell -NoProfile -ExecutionPolicy Bypass -File "$D/rodar_e6.ps1"
Write-Output "V3 OK $(Get-Date -Format 'dd HH:mm')"
