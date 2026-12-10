# 04/12 (victor aprovou, "o que for necessário"): regras gerais de acesso e de vias rápidas. Refaz os pares afetados
# (acesso_casos.py): ida na rede rede_p3s_ac_<com|sem>_exec e volta na rede_p3s_acv_<com|sem>_exec (horário dos parques por sentido).
# Com executivo: todas as rodadas + janela do C1 (ida); sem executivo: TEC, R1–R3. Retomável (lotes existentes são reaproveitados).
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$redes = @(@('ida', 'ac'), @('volta', 'acv'))
foreach ($k in 'TEC','R1','R2','R3','W10','W15') {
  foreach ($p in $redes) {
    & $Rs @("$D/simular.R", '--threads=8', "--rede=rede_p3s_$($p[1])_com_exec", "--tp=$k", "--sentido=$($p[0])", "--casos=$D/casos_acesso_$($p[0]).csv", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_ac_$k") *>> (Join-Path $root "$D/simular_ac_$k.log")
    Write-Output "com $k $($p[0]) exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm')"
  }
}
& $Rs @("$D/janela_c1_minutos.R", 'rede_p3s_ac_com_exec', '45', "$D/casos_acesso_ida.csv") *> (Join-Path $root "$D/janela_ac.log")
Write-Output "janela exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm')"
foreach ($p in $redes) {
  $J = "$D/rede_p3s_$($p[1])_com_exec"; $S = "$D/rede_p3s_$($p[1])_sem_exec"
  if (-not (Test-Path $S)) {
    New-Item -ItemType Directory $S | Out-Null
    Copy-Item "$J/rio.osm.pbf", "$J/mdt_fabdem.tif", "$J/caminhada_pre.csv", "$J/caminhada_pos.csv", "$J/caminhada_direta.csv", "$J/bike_docas.csv", "$J/bike_docas_vias_rapidas.csv" $S
    Copy-Item "$D/rede_p3s_sem_exec/rio_integrado_novembro_2026_sem_exec_conectores.zip" $S
    Copy-Item "$D/rede_p3s_sem_exec/refs_TEC" $S -Recurse
  }
}
foreach ($k in 'TEC','R1','R2','R3') {
  foreach ($p in $redes) {
    & $Rs @("$D/simular.R", '--threads=8', "--rede=rede_p3s_$($p[1])_sem_exec", "--tp=$k", "--sentido=$($p[0])", "--casos=$D/casos_acesso_$($p[0]).csv", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_ac_$k") *>> (Join-Path $root "$D/simular_ac_sem_$k.log")
    Write-Output "sem $k $($p[0]) exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm')"
  }
}
Write-Output "AC RODADAS OK $(Get-Date -Format 'dd HH:mm')"
