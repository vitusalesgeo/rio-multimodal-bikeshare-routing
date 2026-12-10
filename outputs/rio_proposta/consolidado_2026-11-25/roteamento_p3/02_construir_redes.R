# P3 — redes R5 com relevo (custo TOBLER para caminhada e bicicleta) em pastas novas. Não altera a rede existente.
# rede_mde_sem_exec: GTFS integrado sem executivos (referência principal); rede_mde_com_exec: GTFS integrado completo.
options(java.parameters = "-Xmx5G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r)})
bank <- "outputs/rio_proposta/banco_analitico"; p3 <- "outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3"
orig <- file.path(bank, "oferta_novembro_2026/rede_integrada")
mde <- "outputs/rio_proposta/consolidado_2026-11-25/dados_brutos/mde/mde_rio_alos_rtc_4326.tif"
for (nome in c("rede_mde_sem_exec", "rede_mde_com_exec")) {
  d <- file.path(p3, nome); dir.create(d, showWarnings = FALSE)
  if (file.exists(file.path(d, "network.dat"))) { message("existe ", nome); next }
  file.copy(file.path(orig, "rio.osm.pbf"), d)
  file.copy(mde, file.path(d, "mde_rio.tif"))
  if (nome == "rede_mde_com_exec") file.copy(file.path(orig, "rio_integrado_novembro_2026.zip"), d)
  t0 <- Sys.time()
  net <- setup_r5(d, verbose = FALSE, elevation = "TOBLER")
  message(nome, " construída em ", round(as.numeric(difftime(Sys.time(), t0, units = "mins")), 1), " min")
  stop_r5(net); rJava::.jgc(R.gc = TRUE)
}
