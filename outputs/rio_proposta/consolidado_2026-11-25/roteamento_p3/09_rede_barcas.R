# Rede P3 com travessias aquaviárias (03/12/2026): mesma OSM + FABDEM suavizado da rede_p3s_com_exec, GTFS com barcas
# (08_gtfs_barcas.py). Pasta nova rede_p3s_barcas_com_exec; arquivos auxiliares (refs_TEC, matrizes de caminhada e de bike)
# copiados da rede de referência, porque a travessia não altera a caminhada nem o pedal.
# Checagem: caminhada pura de O0069 (Ilha da Gigóia) até o píer da ilha e até o metrô Jardim Oceânico.
options(java.parameters = "-Xmx5G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table)})
p3 <- "outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3"
ref <- file.path(p3, "rede_p3s_com_exec"); d <- file.path(p3, "rede_p3s_barcas_com_exec")
dir.create(d, showWarnings = FALSE)
if (!file.exists(file.path(d, "network.dat"))) {
  file.copy(file.path(ref, c("rio.osm.pbf", "mdt_fabdem.tif")), d)
  file.copy(file.path(p3, "gtfs_conectores/rio_integrado_novembro_2026_conectores_barcas.zip"), d)
  t0 <- Sys.time(); net <- setup_r5(d, verbose = FALSE, elevation = "TOBLER")
  message("rede construída em ", round(as.numeric(difftime(Sys.time(), t0, units = "mins")), 1), " min")
} else net <- setup_r5(d, verbose = FALSE, elevation = "TOBLER")
for (f in c("bike_docas.csv", "caminhada_pre.csv", "caminhada_pos.csv", "caminhada_direta.csv")) if (!file.exists(file.path(d, f))) file.copy(file.path(ref, f), d)
if (!dir.exists(file.path(d, "refs_TEC"))) { dir.create(file.path(d, "refs_TEC")); file.copy(list.files(file.path(ref, "refs_TEC"), full.names = TRUE), file.path(d, "refs_TEC")) }
o <- fread("outputs/rio_proposta/consolidado_2026-11-25/amostra_cenarios_cnefe_2026-11-25.csv")[id == "O0069", .(id, lat, lon)]
alvos <- data.table(id = c("pier_ilha", "pier_continente", "metro_jardim_oceanico"), lat = c(-23.005423, -23.005841, -23.006807), lon = c(-43.309271, -43.309554, -43.310938))
w <- travel_time_matrix(net, origins = o, destinations = alvos, mode = "WALK", max_trip_duration = 60L, departure_datetime = as.POSIXct("2026-11-12 07:00:00"), progress = FALSE)
print(w)
tp <- travel_time_matrix(net, origins = o, destinations = alvos[3], mode = c("WALK", "TRANSIT"), max_trip_duration = 60L, departure_datetime = as.POSIXct("2026-11-12 07:00:00"), progress = FALSE)
print(tp)
stop_r5(net); message("REDE BARCAS OK")
