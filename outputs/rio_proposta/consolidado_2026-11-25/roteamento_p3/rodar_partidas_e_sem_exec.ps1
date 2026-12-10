# P3 (27/11, pedido do victor): 1) referência de ida recalculada com as regras da P3; 3) última partida do C2 (grade de 5 min +
# refino de 1 min); 2) contrafactual sem executivo (preparação + TEC e R1–R3 na rede_p3s_sem_exec). Lotes existentes são reaproveitados.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$T = '--threads=8'
function Invoke-Etapa($nome, $argumentos) {
  $log = Join-Path $root "$D/$nome.log"
  & $Rs @argumentos *>> $log
  if ($LASTEXITCODE -ne 0) { Write-Output "FALHOU $nome exit $LASTEXITCODE"; exit 1 }
  Write-Output "OK $nome $(Get-Date -Format HH:mm)"
}
function Invoke-Py($etapa) { & python "$D/partidas_casos.py" $etapa *>> (Join-Path $root "$D/partidas_casos.log"); Write-Output "py $etapa exit $LASTEXITCODE" }
# 1) referência P3
Invoke-Py 'ref_busca'
Invoke-Etapa 'simular_ref_busca' @("$D/simular.R", $T, '--tp=TEC', '--sentido=ida', "--casos=$D/casos_ref_busca.csv", '--saida=lotes_ref_busca')
Invoke-Py 'ref_final'
foreach ($k in 'TEC','R1','R2','R3') { Invoke-Etapa "simular_ref_final_$k" @("$D/simular.R", $T, "--tp=$k", '--sentido=ida', "--casos=$D/casos_ref_final.csv", "--saida=lotes_ref_final_$k") }
# 3) última partida do C2: grade de 5 min e refino de 1 min (TEC)
Invoke-Etapa 'simular_ida_grade_TEC' @("$D/simular.R", $T, '--tp=TEC', '--sentido=ida', '--deslocamentos=-20,-15,-10,-5,5,10', '--saida=lotes_ida_grade_TEC')
Invoke-Py 'refino'
Invoke-Etapa 'simular_ida_refino_TEC' @("$D/simular.R", $T, '--tp=TEC', '--sentido=ida', "--casos=$D/casos_refino_c2.csv", '--saida=lotes_ida_refino_TEC')
Write-Output "PARTIDAS OK $(Get-Date -Format HH:mm)"
# 2) contrafactual sem executivo
$env:P3_TP = 'TEC'
Invoke-Etapa 'preparar_sem_exec' @("$D/preparar.R", 'rede_p3s_sem_exec')
foreach ($k in 'TEC','R1','R2','R3') { Invoke-Etapa "simular_sem_exec_$k" @("$D/simular.R", $T, '--rede=rede_p3s_sem_exec', "--tp=$k") }
Write-Output "SEM_EXEC OK $(Get-Date -Format HH:mm)"
