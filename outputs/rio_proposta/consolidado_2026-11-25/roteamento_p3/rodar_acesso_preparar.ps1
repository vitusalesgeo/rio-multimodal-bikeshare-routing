# 04/12 (victor aprovou): redes com as regras gerais de acesso (acesso_regra.py + java_osm/RestringirAcesso.java sobre a rede do
# Jardim Botânico fechado), uma por sentido porque o horário dos parques é avaliado na janela de cada sentido:
#   rede_p3s_ac_com_exec  (ida, 06:00–08:00)   e   rede_p3s_acv_com_exec (volta, 16:40–19:00).
# Prepara as matrizes de caminhada e pedal com relevo e o ajuste das vias rápidas (vias_rapidas_regra.csv) em cada uma.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$P3 = Join-Path $root $D
$jar = Join-Path $root 'work\r-cache\R\r5r\r5_jar_v7.5.1\r5-v7.5-1-gf3631e9-all.jar'
$java = 'C:\Program Files\Eclipse Adoptium\jdk-21.0.9.10-hotspot\bin\java.exe'
$log = Join-Path $P3 'acesso_preparar.log'
foreach ($par in @(@('ida', 'rede_p3s_ac_com_exec'), @('volta', 'rede_p3s_acv_com_exec'))) {
  $s = $par[0]; $rede = $par[1]; $N = Join-Path $P3 $rede
  if (-not (Test-Path $N)) { New-Item -ItemType Directory $N | Out-Null }
  if (-not (Test-Path "$N\rio.osm.pbf")) {
    Push-Location (Join-Path $P3 'java_osm')
    & $java -Xmx5G -cp "$jar;." RestringirAcesso "$P3\rede_p3s_jb_com_exec\rio.osm.pbf" "$N\rio.osm.pbf" "$P3\acesso_foot_no_$s.txt" "$P3\acesso_bike_no_$s.txt" *>> $log
    Pop-Location
    Copy-Item "$P3\rede_p3s_jb_com_exec\mdt_fabdem.tif", "$P3\rede_p3s_jb_com_exec\rio_integrado_novembro_2026_conectores.zip" $N
    Copy-Item "$P3\rede_p3s_jb_com_exec\refs_TEC" $N -Recurse
  }
  $env:P3_TP = 'TEC'
  & $Rs "$D/preparar.R" $rede *>> $log
  Write-Output "$s preparar exit $LASTEXITCODE $(Get-Date -Format HH:mm)"
  $env:P3_REDE = $rede
  & $Rs "$D/bike_docas_vias_rapidas.R" *>> $log
  Write-Output "$s vias_rapidas exit $LASTEXITCODE $(Get-Date -Format HH:mm)"
}
