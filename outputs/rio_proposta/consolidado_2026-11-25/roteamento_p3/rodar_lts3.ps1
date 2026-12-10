# 30/11 (victor): sensibilidade LTS 3 para o pedal (C1 inalterado). TEC e R1–R3 com bike_docas_lts3; pós-processamento com sufixo _lts3.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
function Invoke-Etapa($nome, $argumentos) {
  & $Rs @argumentos *>> (Join-Path $root "$D/$nome.log")
  if ($LASTEXITCODE -ne 0) { Write-Output "FALHOU $nome exit $LASTEXITCODE"; exit 1 }
  Write-Output "OK $nome $(Get-Date -Format HH:mm)"
}
Invoke-Etapa 'bike_docas_lts3' @("$D/bike_docas_lts.R", '3')
foreach ($k in 'TEC','R1','R2','R3') { Invoke-Etapa "simular_lts3_$k" @("$D/simular.R", '--threads=8', "--tp=$k", '--bike=bike_docas_lts3.csv', "--saida=lotes_lts3_$k") }
$env:P3_REDE = 'rede_p3s_com_exec'; $env:P3_VAR = 'lts3'
$log = Join-Path $root "$D/pos_lts3.log"
& python "$D/pos_processar.py" pontes *>> $log; & $Rs "$D/pontes_caminhada.R" '_lts3' *>> $log; & python "$D/pos_processar.py" final tarifas *>> $log
Write-Output "pos exit $LASTEXITCODE"
Write-Output "LTS3 OK $(Get-Date -Format HH:mm)"