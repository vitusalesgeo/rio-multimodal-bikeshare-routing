# 30/11 (victor): bike não trafega no Túnel do Pasmado (via expressa). O OSM permite a pé (foot=yes), então o efeito modelado é
# "desmontar e empurrar" no túnel: todas as vias LTS 4 passam a LTS 3 (via new_lts), exceto o Pasmado (osm 14799164), e o pedal é
# calculado com max_lts = 3 — só o Pasmado fica acima do limite. Mesmo critério de preparar.R. Saída: <rede>/bike_docas_sem_pasmado.csv
options(java.parameters = "-Xmx4G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table)})
p3 <- "outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3"; root <- file.path(p3, "rede_p3s_com_exec")
lts <- as.data.table(readRDS(file.path(p3, "arestas_lts.rds")))
novo <- unique(lts[bicycle_lts == 4 & osm_id != 14799164, .(osm_id)])[, max_lts := 3L]
docas <- fread("outputs/rio_proposta/piloto_800x8/docas_20261112_1640.csv")[is_installed == TRUE, .(id, lon, lat)]
net <- setup_r5(root, verbose = FALSE, elevation = "TOBLER")
z <- as.data.table(travel_time_matrix(net, origins = docas, destinations = docas, mode = "BICYCLE", bike_speed = 12, max_lts = 3L, new_lts = novo,
     max_bike_time = 15L, max_trip_duration = 15L, departure_datetime = as.POSIXct("2026-11-12 08:00:00", tz = "America/Sao_Paulo"),
     time_window = 1L, percentiles = 50L, n_threads = 4L, progress = FALSE))
z <- z[is.finite(travel_time_p50) & travel_time_p50 <= 15]
fwrite(z, file.path(root, "bike_docas_sem_pasmado.csv"))
message("OK pares=", nrow(z))
stop_r5(net)
