# Auditoria de acessos (ESPECIFICACAO_P3 4c): paradas de trem, metrô, BRT e VLT a até 1,2 km de cada prédio.
# Compara a caminhada pela rede (rede plana existente, sem relevo) com a distância em linha reta e marca razão > 2.
options(java.parameters = "-Xmx3G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table); library(sf)})
bank <- "outputs/rio_proposta/banco_analitico"; out <- "outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3"
zipf <- file.path(bank, "oferta_novembro_2026/rede_integrada/rio_integrado_novembro_2026.zip")
d <- file.path(tempdir(), "aud"); dir.create(d, showWarnings = FALSE); unzip(zipf, files = c("stops.txt", "routes.txt", "trips.txt", "stop_times.txt"), exdir = d)
stops <- fread(file.path(d, "stops.txt"), colClasses = list(character = "stop_id"))
routes <- fread(file.path(d, "routes.txt"), colClasses = list(character = "route_id"))[route_type %in% c(0L, 1L, 2L, 702L)]
trips <- fread(file.path(d, "trips.txt"), colClasses = list(character = c("route_id", "trip_id")))[route_id %in% routes$route_id]
st <- unique(fread(file.path(d, "stop_times.txt"), select = c("trip_id", "stop_id"), colClasses = list(character = c("trip_id", "stop_id")))[trip_id %in% trips$trip_id, .(stop_id)])
est <- stops[stop_id %in% st$stop_id, .(id = stop_id, nome = stop_name, lat = stop_lat, lon = stop_lon)]
p <- fread(file.path(bank, "universo_v2/pontos_roteamento.csv"), encoding = "UTF-8")[, .(id, lat, lon)]
E <- st_transform(st_as_sf(est, coords = c("lon", "lat"), crs = 4326, remove = FALSE), 31983)
P <- st_transform(st_as_sf(p, coords = c("lon", "lat"), crs = 4326, remove = FALSE), 31983)
dm <- st_distance(E, P); par <- which(units::drop_units(dm) <= 1200, arr.ind = TRUE)
cand <- data.table(est = est$id[par[, 1]], predio = p$id[par[, 2]], reta_m = round(units::drop_units(dm)[par]))
net <- setup_r5(file.path(bank, "oferta_novembro_2026/rede_integrada"), verbose = FALSE)
w <- as.data.table(travel_time_matrix(net, origins = est[id %in% cand$est], destinations = p, mode = "WALK", walk_speed = 4.8,
     max_walk_time = 60L, max_trip_duration = 60L, departure_datetime = as.POSIXct("2026-11-12 07:30:00", tz = "America/Sao_Paulo"), progress = FALSE))
if (nrow(w) && all(w$from_id %in% p$id)) setnames(w, c("from_id", "to_id"), c("to_id", "from_id"))
cand <- merge(cand, w[, .(est = from_id, predio = to_id, pe_min = travel_time_p50)], by = c("est", "predio"), all.x = TRUE)
cand <- merge(cand, est[, .(est = id, nome)], by = "est")
cand[, pe_reta_min := reta_m / 80]
cand[, razao := round(pe_min / pmax(pe_reta_min, 1), 2)]
cand[, suspeito := is.na(pe_min) | razao > 2]
setorder(cand, predio, -razao)
fwrite(cand, file.path(out, "auditoria_acessos_estacoes.csv"))
print(cand[suspeito == TRUE], nrows = 200)
message("TOTAL ", nrow(cand), " SUSPEITOS ", cand[suspeito == TRUE, .N])
stop_r5(net)
