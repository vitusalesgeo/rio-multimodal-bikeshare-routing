# 03/12: O0069 (Ilha da Gigóia) roteada a partir do píer do continente, em todas as rodadas da referência (fronteira TEC/R1–R3/W10/W15
# com pedal sem vias rápidas), janela do C1 (minutos) e sensibilidade da volta. Pasta rede_p3s_gigoia_com_exec (rede = links da com_exec).
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$com = @('--threads=6', '--rede=rede_p3s_gigoia_com_exec', '--bike=bike_docas_vias_rapidas.csv', "--amostra=$D/amostra_cenarios_cnefe_2026-11-25_gigoia.csv", '--refs_parcial=1')
foreach ($k in 'TEC','R1','R2','R3','W10','W15') {
  & $Rs (@("$D/simular.R", "--tp=$k", "--casos=$D/casos_gigoia.csv", "--saida=lotes_gigoia_$k") + $com) *>> (Join-Path $root "$D/simular_gigoia.log")
  Write-Output "GIGOIA $k exit $LASTEXITCODE $(Get-Date -Format HH:mm)"
  & $Rs (@("$D/simular.R", "--tp=$k", '--sentido=volta', "--casos=$D/casos_gigoia_volta_sens.csv", "--saida=lotes_volta_sens_gigoia_$k") + $com) *>> (Join-Path $root "$D/simular_gigoia.log")
  Write-Output "SENS $k exit $LASTEXITCODE $(Get-Date -Format HH:mm)"
}
$env:P3_AMOSTRA = "$D/amostra_cenarios_cnefe_2026-11-25_gigoia.csv"
& $Rs @("$D/janela_c1_minutos.R", 'rede_p3s_gigoia_com_exec', '45') *>> (Join-Path $root "$D/simular_gigoia.log")
Write-Output "JANELA exit $LASTEXITCODE $(Get-Date -Format HH:mm)"
Write-Output 'GIGOIA OK'
