# 04/12: encadeia, depois de rodar_acesso_preparar.ps1, a seleção dos pares afetados e o reroteamento.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$P3 = "$RIO_ROOT_DIR\outputs\rio_proposta\consolidado_2026-11-25\roteamento_p3"
Set-Location $P3
python -X utf8 acesso_casos.py *> (Join-Path $P3 'acesso_casos.log')
Write-Output "casos exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm')"
if ($LASTEXITCODE -ne 0) { exit 1 }
powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $P3 'rodar_acesso.ps1')
