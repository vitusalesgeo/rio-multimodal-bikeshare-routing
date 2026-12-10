# Pós-processamento 27/11: com executivo (referência P3 recalculada) e contrafactual sem executivo; última partida do C2.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$log = Join-Path $root "$D/pos_27nov.log"
foreach ($rede in 'rede_p3s_com_exec','rede_p3s_sem_exec') {
  $env:P3_REDE = $rede; $suf = if ($rede -eq 'rede_p3s_com_exec') { '' } else { '_sem_exec' }
  & python "$D/pos_processar.py" pontes *>> $log; Write-Output "pontes $rede exit $LASTEXITCODE"
  & $Rs "$D/pontes_caminhada.R" $suf *>> $log; Write-Output "caminhada $rede exit $LASTEXITCODE"
  & python "$D/pos_processar.py" final tarifas *>> $log; Write-Output "final $rede exit $LASTEXITCODE"
}
$env:P3_REDE = 'rede_p3s_com_exec'
& python "$D/ultima_partida_p3.py" *>> $log; Write-Output "ultima_partida exit $LASTEXITCODE"
Write-Output 'POS OK'
