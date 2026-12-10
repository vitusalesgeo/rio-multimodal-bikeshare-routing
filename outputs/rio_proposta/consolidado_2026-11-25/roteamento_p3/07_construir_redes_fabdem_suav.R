# P3 — redes finais: OSM + MDT FABDEM suavizado (gaussiano ~180 m, 26/11; o bruto deixava Copacabana +13%) (TOBLER) + GTFS com conectores nos complexos integrados.
# rede_p3_com_exec (referência principal) e rede_p3_sem_exec (contrafactual sem executivos). Pastas novas.
# Ao final, checagem do pedal doca→doca contra a rede plana em áreas planas (Copacabana/Leblon e Barra) e em morro.
options(java.parameters = "-Xmx5G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table)})
bank <- "outputs/rio_proposta/banco_analitico"; p3 <- "outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3"
mdt <- "outputs/rio_proposta/consolidado_2026-11-25/dados_brutos/mde/mdt_rio_fabdem_suav6_4326.tif"
gtfs <- c(rede_p3s_com_exec = "rio_integrado_novembro_2026_conectores.zip", rede_p3s_sem_exec = "rio_integrado_novembro_2026_sem_exec_conectores.zip")
for (nome in names(gtfs)) {
  d <- file.path(p3, nome); dir.create(d, showWarnings = FALSE)
  if (!file.exists(file.path(d, "network.dat"))) {
    file.copy(file.path(bank, "oferta_novembro_2026/rede_integrada/rio.osm.pbf"), d)
    file.copy(mdt, file.path(d, "mdt_fabdem.tif"))
    file.copy(file.path(p3, "gtfs_conectores", gtfs[[nome]]), d)
    t0 <- Sys.time(); net <- setup_r5(d, verbose = FALSE, elevation = "TOBLER")
    message(nome, " construída em ", round(as.numeric(difftime(Sys.time(), t0, units = "mins")), 1), " min")
    if (nome == "rede_p3s_com_exec") {
      docas <- fread("outputs/rio_proposta/piloto_800x8/docas_20261112_1640.csv")[is_installed == TRUE, .(id, lat, lon)]
      m <- as.data.table(travel_time_matrix(net, origins = docas, destinations = docas, mode = "BICYCLE", bike_speed = 12, max_lts = 4L,
           max_bike_time = 30L, max_trip_duration = 30L, departure_datetime = as.POSIXct("2026-11-12 07:00:00"), progress = FALSE))
      fwrite(m, file.path(d, "bike_docas_30min_fabdem.csv"))
    }
    stop_r5(net); rJava::.jgc(R.gc = TRUE)
  }
}
message("REDES OK")
