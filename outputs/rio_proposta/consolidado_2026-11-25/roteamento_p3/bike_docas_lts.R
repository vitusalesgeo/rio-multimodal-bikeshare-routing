# P3 (30/11): matriz de pedal doca → doca com nível de estresse máximo (LTS) parametrizado, para a sensibilidade LTS 3.
# Mesmo critério de preparar.R (5–15 min, 12 km/h, relevo TOBLER). Uso: Rscript bike_docas_lts.R 3 → <rede>/bike_docas_lts3.csv
lts <- as.integer(commandArgs(trailingOnly = TRUE)[1])
options(java.parameters = "-Xmx4G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table)})
p3 <- "outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3"; root <- file.path(p3, Sys.getenv("P3_REDE", "rede_p3s_com_exec"))  # 04/12: rede por variável (redes ac/acv)
docas <- fread("outputs/rio_proposta/piloto_800x8/docas_20261112_1640.csv")[is_installed == TRUE, .(id, lon, lat)]
net <- setup_r5(root, verbose = FALSE, elevation = "TOBLER")
z <- as.data.table(travel_time_matrix(net, origins = docas, destinations = docas, mode = "BICYCLE", bike_speed = 12, max_lts = lts,
     max_bike_time = 15L, max_trip_duration = 15L, departure_datetime = as.POSIXct("2026-11-12 08:00:00", tz = "America/Sao_Paulo"),
     time_window = 1L, percentiles = 50L, n_threads = 4L, progress = FALSE))
z <- z[is.finite(travel_time_p50) & travel_time_p50 <= 15]
fwrite(z, file.path(root, sprintf("bike_docas_lts%d.csv", lts)))
message("BIKE LTS", lts, " pares=", nrow(z))
stop_r5(net)
