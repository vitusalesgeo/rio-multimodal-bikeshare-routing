# 30/11: pós-processamento completo depois do Jardim Botânico fechado (pontes, final, tarifas, última partida, dia).
# Antes, guarda uma cópia do banco e dos resumos atuais em versoes_2026-11-30_pre_jb/.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$V = "$root/$D/versoes_2026-11-30_pre_jb"
if (-not (Test-Path $V)) {
  New-Item -ItemType Directory $V | Out-Null
  Copy-Item "$root/outputs/rio_proposta/consolidado_2026-11-25/rio_consolidado.sqlite" $V
  Get-ChildItem "$root/$D" -File | Where-Object { $_.Name -match '^(auditoria_p3.*\.json|pontes_.*\.csv)$' } | Copy-Item -Destination $V
}
Set-Location $root
$Rs = $RSCRIPT_EXE
$env:P3_REDE = 'rede_p3s_com_exec'
& python "$D/pos_processar.py" pontes *>> (Join-Path $root "$D/pos_jb.log"); & $Rs "$D/pontes_caminhada.R" *>> (Join-Path $root "$D/pos_jb.log")
$env:P3_REDE = 'rede_p3s_sem_exec'
& python "$D/pos_processar.py" pontes *>> (Join-Path $root "$D/pos_jb.log"); & $Rs "$D/pontes_caminhada.R" '_sem_exec' *>> (Join-Path $root "$D/pos_jb.log")
powershell -NoProfile -ExecutionPolicy Bypass -File "$root\$D\rodar_pos_30nov.ps1"
Write-Output "POS JB OK $(Get-Date -Format HH:mm)"
