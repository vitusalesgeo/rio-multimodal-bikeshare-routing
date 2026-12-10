# 02/12 (victor): cenário observacional de e-bike. Matriz doca -> doca de pedal com e-bike (velocidade de cruzeiro 16 km/h, contra
# 12 km/h da convencional), mesma rede com relevo (TOBLER) e LTS 4. O efeito das vias rápidas entra no pós-processamento pela mesma
# aproximação das variantes (delta medido a 12 km/h, reescalado por 12/16). Saída: rede_p3s_com_exec/bike_docas_ebike16.csv
options(java.parameters = "-Xmx4G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table)})
args <- commandArgs(trailingOnly = TRUE); v <- if (length(args)) as.numeric(args[1]) else 16
p3 <- "outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3"; root <- file.path(p3, Sys.getenv("P3_REDE", "rede_p3s_com_exec"))  # 04/12: rede por variável (redes ac/acv)
docas <- fread("outputs/rio_proposta/piloto_800x8/docas_20261112_1640.csv")[is_installed == TRUE, .(id, lon, lat)]
net <- setup_r5(root, verbose = FALSE, elevation = "TOBLER")
m <- as.data.table(travel_time_matrix(net, origins = docas, destinations = docas, mode = "BICYCLE", bike_speed = v, max_lts = 4L,
       max_bike_time = 15L, max_trip_duration = 15L, departure_datetime = as.POSIXct("2026-11-12 08:00:00", tz = "America/Sao_Paulo"),
       time_window = 1L, percentiles = 50L, n_threads = 4L, progress = FALSE))
m <- m[is.finite(travel_time_p50) & travel_time_p50 <= 15]
fwrite(m, file.path(root, sprintf("bike_docas_ebike%d.csv", as.integer(v))))
message("EBIKE OK pares=", nrow(m))
stop_r5(net)
