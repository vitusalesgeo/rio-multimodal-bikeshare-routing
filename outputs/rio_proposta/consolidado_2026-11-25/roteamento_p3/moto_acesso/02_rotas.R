# 07/12: rota viária (CAR, menor caminho) de cada perna de moto de pernas.csv na rede rede_p3s_ac_com_exec; distância e geometria.
# O tempo da moto não vem do R5 (velocidade livre do OSM): é calculado depois com 22 km/h + 4 min de espera (mesma premissa do texto).
options(java.parameters = "-Xmx6G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table); library(sf)})
p3 <- "outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3"; out <- file.path(p3, "moto_acesso")
pe <- fread(file.path(out, "pernas.csv"))
o <- pe[, .(id, lat = o_lat, lon = o_lon)]; d <- pe[, .(id, lat = d_lat, lon = d_lon)]
r5 <- setup_r5(file.path(p3, "rede_p3s_ac_com_exec"), verbose = FALSE)
it <- detailed_itineraries(r5, origins = o, destinations = d, mode = "CAR", departure_datetime = as.POSIXct("2026-11-12 07:00:00"),
                           max_trip_duration = 180, shortest_path = TRUE, drop_geometry = FALSE, n_threads = 8, progress = FALSE)
it <- it[, c("from_id", "total_distance", "geometry")]
it$wkt <- st_as_text(st_geometry(it))
fwrite(st_drop_geometry(it), file.path(out, "rotas.csv"))
message("ROTAS OK ", nrow(it), " de ", nrow(pe))
stop_r5(r5)
