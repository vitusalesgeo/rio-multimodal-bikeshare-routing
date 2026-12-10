# 04/12: refaz o pós-processamento da rede sem executivo depois de lotes_acx_<k> e os produtos que dependem dela.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$log = Join-Path $root "$D/pos_acx.log"
function Step($nome, $blk) { & $blk *>> $log; Write-Output "$nome exit $LASTEXITCODE $(Get-Date -Format HH:mm)" }
$env:P3_REDE = 'rede_p3s_sem_exec'
Step 'pontes sem' { python "$D/pos_processar.py" pontes }
$env:P3_AMOSTRA = "$D/amostra_cenarios_cnefe_2026-11-25_gigoia.csv"
Step 'pontes_caminhada sem' { & $Rs "$D/pontes_caminhada.R" '_sem_exec' }
Remove-Item Env:P3_AMOSTRA
Step 'final sem' { python "$D/pos_processar.py" final tarifas }
$env:P3_REDE = 'rede_p3s_com_exec'
foreach ($s in 'ultima_partida_p3.py','dia_p3.py','disparidades_p3.py','opcao_so_bike.py','c3_cenario_proprio.py') { Step $s { python "$D/$s" } }
Write-Output 'POS ACX OK'
