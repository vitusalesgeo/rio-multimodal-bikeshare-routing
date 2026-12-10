# 04/12: na rede sem executivo, 1.688 pares afetados pelas vias rápidas (casos_vias_rapidas.csv) ficaram fora de casos_acesso.csv e
# ainda usavam a aproximação do Δ (soma minutos ao porta a porta sem refazer a baldeação). Refaz esses pares nas redes ac/acv sem executivo,
# em lotes_acx_<k> (pasta própria, para não colidir com os horários de lotes_ac_<k>). O pos_processar.py lê casos_acesso_sem_extra.csv.
$ErrorActionPreference = 'Continue'
$RIO_ROOT_DIR = if ($env:RIO_ROOT) { $env:RIO_ROOT } else { (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path }  # raiz do repositório
$RSCRIPT_EXE = if ($env:RSCRIPT) { $env:RSCRIPT } elseif (Get-Command Rscript -ErrorAction SilentlyContinue) { 'Rscript' } else { 'C:\Program Files\R\R-4.5.1\bin\Rscript.exe' }
$root = $RIO_ROOT_DIR
Set-Location $root
$Rs = $RSCRIPT_EXE
$D = 'outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3'
python -X utf8 -c "import pandas as pd; P='$D/'; v=pd.read_csv(P+'casos_vias_rapidas.csv'); a=pd.read_csv(P+'casos_acesso.csv'); k=['origem','campus','sentido']; m=v.merge(a[k].assign(_x=1),on=k,how='left'); m=m[m._x.isna()].drop(columns='_x'); m.to_csv(P+'casos_acesso_sem_extra.csv',index=False); [m[m.sentido==s].to_csv(P+f'casos_acesso_sem_extra_{s}.csv',index=False) for s in ('ida','volta')]; print(len(m))"
$redes = @(@('ida', 'ac'), @('volta', 'acv'))
foreach ($k in 'TEC','R1','R2','R3') {
  foreach ($p in $redes) {
    & $Rs @("$D/simular.R", '--threads=8', "--rede=rede_p3s_$($p[1])_sem_exec", "--tp=$k", "--sentido=$($p[0])", "--casos=$D/casos_acesso_sem_extra_$($p[0]).csv", '--bike=bike_docas_vias_rapidas.csv', "--saida=lotes_acx_$k") *>> (Join-Path $root "$D/simular_acx_sem_$k.log")
    Write-Output "sem extra $k $($p[0]) exit $LASTEXITCODE $(Get-Date -Format 'dd HH:mm')"
  }
}
Write-Output 'ACX OK'
