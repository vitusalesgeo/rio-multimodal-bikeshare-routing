# Sanidade da rede com travessias (03/12/2026): a barca Cocotá→Praça XV das 7h00 aparece quando é a única opção sensata?
# Itinerários de O0413 (Ilha do Governador, 438 m do píer de Cocotá) até a Praça XV, saindo 6h45, com e sem barcas.
options(java.parameters = "-Xmx5G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table)})
p3 <- "outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3"
o <- fread("outputs/rio_proposta/consolidado_2026-11-25/amostra_cenarios_cnefe_2026-11-25.csv")[id %in% c("O0413", "O0197"), .(id, lat, lon)]
d <- data.table(id = "praca_xv", lat = -22.90244, lon = -43.17320)
for (rede in c("rede_p3s_com_exec", "rede_p3s_barcas_com_exec")) {
  net <- setup_r5(file.path(p3, rede), verbose = FALSE, elevation = "TOBLER")
  for (h in c("06:45:00", "06:55:00")) {
    it <- detailed_itineraries(net, origins = o, destinations = d[rep(1, nrow(o))], mode = c("WALK", "TRANSIT"), departure_datetime = as.POSIXct(paste("2026-11-12", h)),
                               max_trip_duration = 150L, shortest_path = FALSE, drop_geometry = TRUE, max_walk_time = 20L, progress = FALSE)
    it <- as.data.table(it)[, .(total = total_duration[1], rotas = paste(route[mode != "WALK"], collapse = "|")), by = .(from_id, option)]
    cat("\n==", rede, h, "\n"); print(it[order(from_id, total)][, head(.SD, 4), by = from_id])
  }
  stop_r5(net)
}
