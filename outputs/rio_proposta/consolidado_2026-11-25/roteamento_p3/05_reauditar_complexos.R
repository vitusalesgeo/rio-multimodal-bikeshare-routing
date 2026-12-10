# Constrói rede_plana_conectores (sem relevo) e reaudita os mesmos pares da auditoria_complexos_integrados.csv
# com as paradas reposicionadas. Saída: auditoria_complexos_integrados_pos_conectores.csv
options(java.parameters = "-Xmx5G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table)})
p3 <- "outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3"; rede <- file.path(p3, "rede_plana_conectores")
st <- fread(file.path(p3, "stops_corrigido.txt"), colClasses = list(character = "stop_id"))
aud <- fread(file.path(p3, "auditoria_complexos_integrados.csv"))
pts <- st[stop_id %in% c(aud$a, aud$b), .(id = stop_id, lat = stop_lat, lon = stop_lon)]
net <- setup_r5(rede, verbose = FALSE)
w <- as.data.table(travel_time_matrix(net, origins = pts, destinations = pts, mode = "WALK", walk_speed = 4.8, max_walk_time = 30L,
     max_trip_duration = 30L, departure_datetime = as.POSIXct("2026-11-12 07:30:00", tz = "America/Sao_Paulo"), progress = FALSE))
aud <- merge(aud, w[, .(a = from_id, b = to_id, pe_ab_novo = travel_time_p50)], by = c("a", "b"), all.x = TRUE)
aud <- merge(aud, w[, .(b = from_id, a = to_id, pe_ba_novo = travel_time_p50)], by = c("a", "b"), all.x = TRUE)
aud[, pe_novo := pmax(pe_ab_novo, pe_ba_novo, na.rm = TRUE)]
fwrite(aud, file.path(p3, "auditoria_complexos_integrados_pos_conectores.csv"))
print(aud[suspeito == TRUE, .(nome_a, modo_a, nome_b, modo_b, reta_m, antes = pe_min, depois = pe_novo)][order(-antes)], nrows = 60)
message("AINDA >= 5 MIN: ", aud[pe_novo >= 5 | is.na(pe_novo), .N])
stop_r5(net)
