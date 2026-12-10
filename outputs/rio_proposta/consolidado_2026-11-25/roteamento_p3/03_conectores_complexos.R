# Conectores nos complexos integrados (ESPECIFICACAO_P3, 4c). Sem pyosmium na máquina, a ligação é feita no GTFS:
# em cada par suspeito (auditoria_complexos_integrados.csv), a parada MAIS ISOLADA da rede de ruas é reposicionada a
# ~3 m da parada mais bem ligada, de modo que as duas passam a se ligar à mesma aresta (acesso comum). Isolamento =
# proporção de paradas de ônibus a até 400 m que NÃO são alcançadas a pé em 10 min. Gera stops.txt corrigido, aplica
# aos GTFS (com e sem executivos) em cópias novas e registra tudo em conectores_complexos.csv.
options(java.parameters = "-Xmx3G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table); library(sf)})
bank <- "outputs/rio_proposta/banco_analitico"; p3 <- "outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3"
zipf <- file.path(bank, "oferta_novembro_2026/rede_integrada/rio_integrado_novembro_2026.zip")
d <- file.path(tempdir(), "con"); dir.create(d, showWarnings = FALSE); unzip(zipf, files = "stops.txt", exdir = d)
stops <- fread(file.path(d, "stops.txt"), colClasses = list(character = c("stop_id", "parent_station")))
aud <- fread(file.path(p3, "auditoria_complexos_integrados.csv"))[suspeito == TRUE]
alvo <- unique(c(aud$a, aud$b))
S <- st_transform(st_as_sf(stops[, .(stop_id, lat = stop_lat, lon = stop_lon)], coords = c("lon", "lat"), crs = 4326, remove = FALSE), 31983)
onibus <- S[grepl("O00|S0|C0|C9", S$stop_id) & !S$stop_id %in% alvo, ]
net <- setup_r5(file.path(bank, "oferta_novembro_2026/rede_integrada"), verbose = FALSE)
iso <- rbindlist(lapply(alvo, function(s) {
  a <- S[S$stop_id == s, ]; viz <- onibus[units::drop_units(st_distance(onibus, a))[, 1] <= 400, ]
  if (!nrow(viz)) return(data.table(stop_id = s, vizinhos = 0L, isolamento = NA_real_))
  w <- travel_time_matrix(net, origins = data.table(id = s, lat = a$lat, lon = a$lon), destinations = data.table(id = viz$stop_id, lat = viz$lat, lon = viz$lon),
       mode = "WALK", walk_speed = 4.8, max_walk_time = 10L, max_trip_duration = 10L, departure_datetime = as.POSIXct("2026-11-12 07:30:00"), progress = FALSE)
  data.table(stop_id = s, vizinhos = nrow(viz), isolamento = 1 - nrow(w) / nrow(viz))
}))
stop_r5(net)
aud <- merge(aud, iso[, .(a = stop_id, iso_a = isolamento)], by = "a")
aud <- merge(aud, iso[, .(b = stop_id, iso_b = isolamento)], by = "b")
aud[, mover := fifelse(fcoalesce(iso_a, 1) >= fcoalesce(iso_b, 1), a, b)]
aud[, ancora := fifelse(mover == a, b, a)]
# uma parada que precisa ser movida para mais de uma âncora vai para a âncora mais próxima
mov <- aud[order(reta_m)][, .SD[1], by = mover][, .(mover, ancora, reta_m, iso_a, iso_b, nome_a, nome_b)]
mov <- mov[!mover %in% ancora]  # evita cadeia (âncora que também seria movida)
anc <- stops[, .(ancora = stop_id, lat_anc = stop_lat, lon_anc = stop_lon)]
mov <- merge(mov, anc, by = "ancora")
mov <- merge(mov, stops[, .(mover = stop_id, lat_orig = stop_lat, lon_orig = stop_lon)], by = "mover")
mov[, `:=`(lat_novo = lat_anc + 0.000027, lon_novo = lon_anc)]  # ~3 m ao norte da âncora
fwrite(mov, file.path(p3, "conectores_complexos.csv"))
st2 <- copy(stops); st2[mov, on = .(stop_id = mover), `:=`(stop_lat = i.lat_novo, stop_lon = i.lon_novo)]
fwrite(st2, file.path(p3, "stops_corrigido.txt"))
print(mov[, .(mover, nome_a, nome_b, reta_m, iso_a, iso_b, ancora)])
message("PARADAS MOVIDAS ", nrow(mov))
