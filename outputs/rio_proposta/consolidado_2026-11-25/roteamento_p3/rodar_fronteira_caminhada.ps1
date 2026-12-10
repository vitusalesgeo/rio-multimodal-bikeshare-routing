# P3 (27/11, victor): fronteira também na caminhada — rodadas com no máximo 10 e 15 min a pé por trecho (até 4 embarques), na
# referência r5r e na referência P3 recalculada (191 pares); depois pós-processamento (pontes, final, tarifas) e exemplos.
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
foreach ($k in 'W10','W15') {
  Invoke-Etapa "simular_$k" @("$D/simular.R", $T, "--tp=$k")
  Invoke-Etapa "simular_ref_final_$k" @("$D/simular.R", $T, "--tp=$k", '--sentido=ida', "--casos=$D/casos_ref_final.csv", "--saida=lotes_ref_final_$k")
}
$env:P3_REDE = 'rede_p3s_com_exec'
$log = Join-Path $root "$D/pos_fronteira_caminhada.log"
& python "$D/pos_processar.py" pontes *>> $log; Write-Output "pontes exit $LASTEXITCODE"
& $Rs "$D/pontes_caminhada.R" *>> $log; Write-Output "caminhada exit $LASTEXITCODE"
& python "$D/pos_processar.py" final tarifas *>> $log; Write-Output "final exit $LASTEXITCODE"
Write-Output "FRONTEIRA_CAMINHADA OK $(Get-Date -Format HH:mm)"
