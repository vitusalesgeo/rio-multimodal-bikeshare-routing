# 09/12 17:05 — g2d04: a TEC volta falhou na fila (refs_TEC vazia na acv, sobra da rodada que falhou às 16:06) e foi refeita
# em paralelo (g2d04_tec_volta_refeito.*). Este script espera a TEC volta refeita E o fim do g2d04 na fila, e então refaz
# o pós-processamento do g2d04 (pontes, caminhada, final) para que o banco use a TEC volta correta. Não apaga nada.
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$G = "$root\$D\gps_calibracao"
$out = "$G\rodar_gps_v3_parte4.out"
$log = "$G\g2d04_refazer_pos.log"
Set-Location $root
while (-not (Test-Path "$G\g2d04_tec_volta_refeito.fim")) { Start-Sleep 60 }
$fim = Get-Content "$G\g2d04_tec_volta_refeito.fim" -Raw
if ($fim -notmatch 'exit 0') { "TEC volta refeita falhou: $fim" | Out-File $log -Append -Encoding utf8; exit 1 }
while (-not ((Get-Content $out -Encoding Unicode -ErrorAction SilentlyContinue) -match '^=== g2d04 OK|^PAROU|^FALHOU')) { Start-Sleep 60 }
"$(Get-Date -Format 'dd HH:mm') refazendo pós do g2d04" | Out-File $log -Append -Encoding utf8
$env:P3_REDE = 'rede_p3s_g2d04_com_exec'; $env:P3_AC = '1'; $env:P3_VAR = 'base'
python -X utf8 "$D/pos_processar.py" pontes *>> $log; $a = $LASTEXITCODE
& $RSCRIPT_EXE "$D/pontes_caminhada.R" '_g2d04_com_exec_basico' *>> $log; $b = $LASTEXITCODE
python -X utf8 "$D/pos_processar.py" final tarifas *>> $log; $c = $LASTEXITCODE
"$(Get-Date -Format 'dd HH:mm') pos g2d04 refeito: pontes $a caminhada $b final $c" | Out-File $log -Append -Encoding utf8
if (($a + $b + $c) -eq 0) { "g2d04 pos OK" | Out-File "$G\g2d04_refazer_pos.fim" -Encoding utf8 }
python -X utf8 "$G\06_comparar_ganhos.py" *>> $log
