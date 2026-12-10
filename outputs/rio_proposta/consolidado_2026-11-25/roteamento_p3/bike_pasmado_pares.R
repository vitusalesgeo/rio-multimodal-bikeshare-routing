# 30/11: quais pares doca → doca (5–15 min de pedal, bike_docas.csv) têm o traçado de menor tempo pelo Túnel do Pasmado
# (osm 14799164). Alterar o LTS por cenário (new_lts) desativa o relevo no r5r (issue #555), então o túnel não é removido da rede:
# os candidatos de C2 que usam esses pares são descartados no pós-processamento (como inviáveis). Saída: bike_pares_pasmado.csv
options(java.parameters = "-Xmx4G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table); library(sf)})
p3 <- "outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3"; root <- file.path(p3, "rede_p3s_com_exec")
bd <- fread(file.path(root, "bike_docas.csv"))[from_id != to_id & between(travel_time_p50, 5, 15)]
docas <- fread("outputs/rio_proposta/piloto_800x8/docas_20261112_1640.csv")[, .(id, lat, lon)]; setkey(docas, id)
net <- setup_r5(root, verbose = FALSE, elevation = "TOBLER")
tun <- st_transform(st_buffer(st_transform(subset(street_network_to_sf(net)$edges, osm_id == 14799164), 31983), 3), 4326)
# só pares cujo segmento reto passa a até 3 km do túnel
c0 <- st_centroid(st_union(tun))
dd <- function(ids) as.numeric(st_distance(st_as_sf(docas[ids], coords = c("lon", "lat"), crs = 4326), c0))
bd <- bd[dd(from_id) < 4000 | dd(to_id) < 4000]
z <- detailed_itineraries(net, origins = docas[bd$from_id], destinations = docas[bd$to_id], mode = "BICYCLE", departure_datetime = as.POSIXct("2026-11-12 07:00:00", tz = "America/Sao_Paulo"),
       bike_speed = 12, max_lts = 4L, max_bike_time = 20L, max_trip_duration = 25L, shortest_path = TRUE, all_to_all = FALSE, n_threads = 6L, progress = FALSE)
hit <- lengths(st_intersects(z, st_union(tun))) > 0
dentro <- as.numeric(st_length(st_intersection(z[hit, ], st_union(tun))))
out <- as.data.table(st_drop_geometry(z[hit, c("from_id", "to_id")]))[, m_tunel := dentro][m_tunel > 100]
fwrite(out, file.path(p3, "bike_pares_pasmado.csv"))
message("OK testados=", nrow(bd), " pelo Pasmado=", nrow(out))
stop_r5(net)
