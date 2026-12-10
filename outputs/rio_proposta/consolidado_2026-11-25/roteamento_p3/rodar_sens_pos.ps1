# 04/12: fase 2 do refazer das sensibilidades nas redes com as regras gerais de acesso (depois de rodar_sens_redes.ps1).
#   1. saída da volta (rodadas novas na acv) → final com executivo; perfis BSS; veículo anterior; teto de caminhada
#   2. variantes (P3_AC=1: ida na ac, volta na acv): básico (_basico), LTS 3 (_lts3), e-bike 16 km/h (_ebike16)
#   3. análises que leem o banco (última partida, dia, disparidades, só bike, C3, observações de moto e e-bike)
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$log = Join-Path $root "$D/sens_pos.log"
function Step($nome, $blk) { & $blk *>> $log; Write-Output "$nome exit $LASTEXITCODE $(Get-Date -Format HH:mm)" }
$env:P3_REDE = 'rede_p3s_com_exec'
Step 'volta_sens' { python -X utf8 "$D/volta_sens_analise.py" }
Step 'final com' { python -X utf8 "$D/pos_processar.py" final tarifas }
Step 'perfis' { python -X utf8 "$D/perfis_bss_analise.py" }
Step 'veic_ant' { python -X utf8 "$D/veiculo_anterior_analise.py" }
Step 'teto' { python -X utf8 "$D/teto_caminhada_ganhos.py" }
foreach ($v in @(@('base', '_basico'), @('lts3', '_lts3'), @('ebike16', '_ebike16'))) {
  $env:P3_AC = '1'; $env:P3_VAR = $v[0]
  Step "pontes $($v[0])" { python -X utf8 "$D/pos_processar.py" pontes }
  Step "caminhada $($v[0])" { & $Rs "$D/pontes_caminhada.R" $v[1] }
  Step "final $($v[0])" { python -X utf8 "$D/pos_processar.py" final tarifas }
}
Remove-Item Env:P3_AC, Env:P3_VAR
foreach ($s in 'ultima_partida_p3.py','dia_p3.py','disparidades_p3.py','opcao_so_bike.py','c3_cenario_proprio.py','observacoes_moto_ebike.py') { Step $s { python -X utf8 "$D/$s" } }
Write-Output "SENS POS OK $(Get-Date -Format 'dd HH:mm')"
