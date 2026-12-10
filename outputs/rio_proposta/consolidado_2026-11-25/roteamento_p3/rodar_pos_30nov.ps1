# 30/11: pós-processamento com o filtro de C2 por desvio (substitui o de dominância), com e sem executivo, última partida e dia.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$D = "$RIO_ROOT_DIR\outputs\rio_proposta\consolidado_2026-11-25\roteamento_p3"
Set-Location $D
foreach ($rede in 'rede_p3s_com_exec','rede_p3s_sem_exec') { $env:P3_REDE = $rede; & python pos_processar.py final tarifas *> "pos_final_$rede.log"; Write-Output "$rede exit $LASTEXITCODE" }
$env:P3_REDE = 'rede_p3s_com_exec'
& python ultima_partida_p3.py *> ultima_partida.log; Write-Output "ultima exit $LASTEXITCODE"
& python dia_p3.py *> dia.log; Write-Output "dia exit $LASTEXITCODE"
Write-Output 'POS30 OK'
