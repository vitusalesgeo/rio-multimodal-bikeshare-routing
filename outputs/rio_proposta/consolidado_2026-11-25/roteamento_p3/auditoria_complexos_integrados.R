# Auditoria de transferências em complexos integrados: pares de paradas de modos de média/alta capacidade diferentes
# (trem, metrô, BRT, VLT) a até 250 m em linha reta. Compara a caminhada pela rede (rede plana existente) com a reta.
# Marca razão > 2 ou caminhada >= 5 min. Saída: auditoria_complexos_integrados.csv
options(java.parameters = "-Xmx3G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table); library(sf)})
bank <- "outputs/rio_proposta/banco_analitico"; out <- "outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3"
zipf <- file.path(bank, "oferta_novembro_2026/rede_integrada/rio_integrado_novembro_2026.zip")
d <- file.path(tempdir(), "aud2"); dir.create(d, showWarnings = FALSE); unzip(zipf, files = c("stops.txt", "routes.txt", "trips.txt", "stop_times.txt"), exdir = d)
stops <- fread(file.path(d, "stops.txt"), colClasses = list(character = "stop_id"))
routes <- fread(file.path(d, "routes.txt"), colClasses = list(character = "route_id"))[route_type %in% c(0L, 1L, 2L, 702L)]
modo <- c(`0` = "VLT", `1` = "METRO", `2` = "TREM", `702` = "BRT")
trips <- fread(file.path(d, "trips.txt"), colClasses = list(character = c("route_id", "trip_id")))[route_id %in% routes$route_id]
trips <- merge(trips, routes[, .(route_id, route_type)], by = "route_id")
st <- fread(file.path(d, "stop_times.txt"), select = c("trip_id", "stop_id"), colClasses = list(character = c("trip_id", "stop_id")))
st <- unique(merge(st, trips[, .(trip_id, route_type)], by = "trip_id")[, .(stop_id, route_type)])
st[, modo := modo[as.character(route_type)]]
est <- merge(unique(st[, .(stop_id, modo)]), stops[, .(stop_id, nome = stop_name, lat = stop_lat, lon = stop_lon)], by = "stop_id")
E <- st_transform(st_as_sf(est, coords = c("lon", "lat"), crs = 4326, remove = FALSE), 31983)
dm <- units::drop_units(st_distance(E)); par <- which(dm <= 250 & upper.tri(dm), arr.ind = TRUE)
cand <- data.table(a = est$stop_id[par[, 1]], b = est$stop_id[par[, 2]], modo_a = est$modo[par[, 1]], modo_b = est$modo[par[, 2]],
                   nome_a = est$nome[par[, 1]], nome_b = est$nome[par[, 2]], reta_m = round(dm[par]))
cand <- cand[modo_a != modo_b]
pts <- est[stop_id %in% c(cand$a, cand$b), .(id = stop_id, lat, lon)]
net <- setup_r5(file.path(bank, "oferta_novembro_2026/rede_integrada"), verbose = FALSE)
w <- as.data.table(travel_time_matrix(net, origins = pts, destinations = pts, mode = "WALK", walk_speed = 4.8, max_walk_time = 30L,
     max_trip_duration = 30L, departure_datetime = as.POSIXct("2026-11-12 07:30:00", tz = "America/Sao_Paulo"), progress = FALSE))
cand <- merge(cand, w[, .(a = from_id, b = to_id, pe_ab = travel_time_p50)], by = c("a", "b"), all.x = TRUE)
cand <- merge(cand, w[, .(b = from_id, a = to_id, pe_ba = travel_time_p50)], by = c("a", "b"), all.x = TRUE)
cand[, pe_min := pmax(pe_ab, pe_ba, na.rm = TRUE)]
cand[, razao := round(pe_min / pmax(reta_m / 80, 1), 2)]
cand[, suspeito := is.na(pe_min) | razao > 2 | pe_min >= 5]
setorder(cand, -suspeito, -razao)
fwrite(cand, file.path(out, "auditoria_complexos_integrados.csv"))
print(cand[suspeito == TRUE, .(nome_a, modo_a, nome_b, modo_b, reta_m, pe_ab, pe_ba, razao)], nrows = 100)
message("PARES ", nrow(cand), " SUSPEITOS ", cand[suspeito == TRUE, .N])
stop_r5(net)
