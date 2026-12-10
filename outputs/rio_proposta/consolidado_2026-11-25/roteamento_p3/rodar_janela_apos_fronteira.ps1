$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$proj = $RIO_ROOT_DIR
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
$out = $env:FRONTEIRA_SAIDA  # opcional: arquivo com a saída de rodar_fronteira.ps1 em andamento
Set-Location $proj
# espera a fronteira (R1–R3) terminar: memória insuficiente para duas JVMs de 4 GB
if ($out) {
  while (-not (Select-String -Path $out -Pattern 'FRONTEIRA OK|FALHOU' -Quiet)) { Start-Sleep -Seconds 60 }
  if (Select-String -Path $out -Pattern 'FALHOU' -Quiet) { Write-Output 'FRONTEIRA FALHOU'; exit 1 }
  Start-Sleep -Seconds 20
}
& $RSCRIPT_EXE @("$D/janela_c1.R", 'rede_p3s_com_exec', '45') *> (Join-Path $proj "$D/janela_c1.log")
Write-Output "JANELA exit=$LASTEXITCODE $(Get-Date -Format HH:mm)"
Get-Content (Join-Path $proj "$D/janela_c1.log") -Tail 3
