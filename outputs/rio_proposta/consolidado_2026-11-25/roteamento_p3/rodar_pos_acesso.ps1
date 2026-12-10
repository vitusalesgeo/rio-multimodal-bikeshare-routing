# 04/12: pós-processamento completo depois das regras gerais de acesso e vias rápidas (lotes_ac_* nas redes ac/acv).
# Antes, guarda o banco e os resumos atuais em versoes_2026-12-04_pre_regras/.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$V = "$root/$D/versoes_2026-12-04_pre_regras"
if (-not (Test-Path $V)) {
  New-Item -ItemType Directory $V | Out-Null
  Copy-Item "$root/outputs/rio_proposta/consolidado_2026-11-25/rio_consolidado.sqlite" $V
  Get-ChildItem "$root/$D" -File | Where-Object { $_.Name -match '\.(json)$' -or $_.Name -match '^pontes_.*\.csv$' } | Copy-Item -Destination $V
}
$log = Join-Path $root "$D/pos_acesso.log"
function Step($nome, $blk) { & $blk *>> $log; Write-Output "$nome exit $LASTEXITCODE $(Get-Date -Format HH:mm)" }
$env:P3_REDE = 'rede_p3s_com_exec'
Step 'pontes com' { python "$D/pos_processar.py" pontes }
$env:P3_AMOSTRA = "$D/amostra_cenarios_cnefe_2026-11-25_gigoia.csv"
Step 'pontes_caminhada com' { & $Rs "$D/pontes_caminhada.R" }
$env:P3_REDE = 'rede_p3s_sem_exec'
Step 'pontes sem' { python "$D/pos_processar.py" pontes }
Step 'pontes_caminhada sem' { & $Rs "$D/pontes_caminhada.R" '_sem_exec' }
Remove-Item Env:P3_AMOSTRA
$env:P3_REDE = 'rede_p3s_com_exec'
Step 'final1' { python "$D/pos_processar.py" final tarifas }
Step 'volta_sens' { python "$D/volta_sens_analise.py" }
Step 'final2' { python "$D/pos_processar.py" final tarifas }
$env:P3_REDE = 'rede_p3s_sem_exec'
Step 'final sem' { python "$D/pos_processar.py" final tarifas }
$env:P3_REDE = 'rede_p3s_com_exec'
foreach ($s in 'ultima_partida_p3.py','dia_p3.py','disparidades_p3.py','opcao_so_bike.py','c3_cenario_proprio.py') { Step $s { python "$D/$s" } }
Write-Output 'POS ACESSO OK'
