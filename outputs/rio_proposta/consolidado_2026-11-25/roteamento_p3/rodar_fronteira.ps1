$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
foreach ($k in 'R1','R2','R3') {
  & $Rs @("$D/simular.R", '--threads=8', "--tp=$k") *>> (Join-Path $root "$D/simular_$k.log")
  if ($LASTEXITCODE -ne 0) { Write-Output "FALHOU $k"; exit 1 }
  Write-Output "OK $k $(Get-Date -Format HH:mm)"
}
Write-Output 'FRONTEIRA OK'