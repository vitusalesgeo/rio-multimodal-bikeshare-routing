# 30/11 (victor): janela do C1 (todos os minutos, 45 min antes da referência) na rede sem executivo, para que o contrafactual
# confirme o ganho da ida com o mesmo critério da rede de referência; depois as 21 residências do Jardim Botânico na rede jb sem
# executivo, e o pós-processamento completo. Retomável (lotes de minutos já gravados são reaproveitados).
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
& $Rs @("$D/janela_c1_minutos.R", 'rede_p3s_sem_exec', '45') *> (Join-Path $root "$D/janela_sem_exec.log")
Write-Output "janela sem exec exit $LASTEXITCODE $(Get-Date -Format HH:mm)"
& $Rs @("$D/janela_c1_minutos.R", 'rede_p3s_jb_sem_exec', '45', "$D/casos_jardim_botanico.csv") *> (Join-Path $root "$D/janela_jb_sem_exec.log")
Write-Output "janela jb sem exec exit $LASTEXITCODE $(Get-Date -Format HH:mm)"
powershell -NoProfile -ExecutionPolicy Bypass -File "$root\$D\rodar_pos_30nov.ps1"
Write-Output "JANELA SEM EXEC OK $(Get-Date -Format HH:mm)"
