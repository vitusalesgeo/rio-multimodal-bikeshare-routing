# Passada 3 (rede final rede_p3s_com_exec): preparação (TEC), teste curto e roteamento TEC (30+30 s, partida de referência).
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
function Invoke-Etapa($nome, $argumentos) {
  $log = Join-Path $root "$D/$nome.log"
  & $Rs @argumentos *>> $log
  if ($LASTEXITCODE -ne 0) { Write-Output "FALHOU $nome exit $LASTEXITCODE"; exit 1 }
  Write-Output "OK $nome $(Get-Date -Format HH:mm)"
}
$env:P3_TP = 'TEC'
Invoke-Etapa 'preparar_p3s' @("$D/preparar.R", 'rede_p3s_com_exec')
Invoke-Etapa 'teste_TEC' @("$D/simular.R", '--teste', '--threads=8', '--tp=TEC')
Invoke-Etapa 'simular_TEC' @("$D/simular.R", '--threads=8', '--tp=TEC')
Write-Output 'P3 TEC OK'
