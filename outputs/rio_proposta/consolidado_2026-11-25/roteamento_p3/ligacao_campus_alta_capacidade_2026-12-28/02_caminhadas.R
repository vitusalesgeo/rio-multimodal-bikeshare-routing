# 28/12/2026. Passo 2: caminhada pela rede (R5, rede de referência rede_p3s_ac_com_exec, 4,8 km/h, relevo Tobler, como no estudo)
# entre as entradas dos campi e as estações de metrô, trem, BRT e VLT e as docas. Só consulta de caminhada; não altera rede nem resultados.
# Executar a partir da raiz do projeto. Saídas: caminhada_campus_estacao.csv (tempo, os dois sentidos) e mais_proximas.csv (com distância).
options(java.parameters = "-Xmx4G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })
suppressPackageStartupMessages({library(r5r); library(data.table)})
cons <- "outputs/rio_proposta/consolidado_2026-11-25"; out <- file.path(cons, "roteamento_p3/ligacao_campus_alta_capacidade_2026-12-28")
es <- fread(file.path(out, "estacoes.csv"), encoding = "UTF-8"); dc <- fread(file.path(out, "docas.csv"), encoding = "UTF-8")
cp <- fread(file.path(out, "campi.csv"))
alvo <- rbind(es[, .(id, lat, lon)], dc[, .(id, lat, lon)])
net <- setup_r5(file.path(cons, "roteamento_p3/rede_p3s_ac_com_exec"), verbose = FALSE)
dt <- as.POSIXct("2026-11-12 07:30:00", tz = "America/Sao_Paulo")
a <- as.data.table(travel_time_matrix(net, origins = cp, destinations = alvo, mode = "WALK", walk_speed = 4.8, max_walk_time = 60L,
                                      max_trip_duration = 60L, departure_datetime = dt, progress = FALSE))[, sentido := "campus_para_ponto"]
b <- as.data.table(travel_time_matrix(net, origins = alvo, destinations = cp, mode = "WALK", walk_speed = 4.8, max_walk_time = 60L,
                                      max_trip_duration = 60L, departure_datetime = dt, progress = FALSE))[, sentido := "ponto_para_campus"]
setnames(b, c("from_id", "to_id"), c("to_id", "from_id"))
w <- rbind(a, b)[, .(campus = from_id, ponto = to_id, sentido, min = travel_time_p50)]
fwrite(w, file.path(out, "caminhada_campus_estacao.csv"))
# mais próxima de cada modo e doca mais próxima (sentido campus -> ponto): distância pelo caminho mais curto
w1 <- merge(w[sentido == "campus_para_ponto"], rbind(es[, .(ponto = id, nome, modo)], dc[, .(ponto = id, nome = nome_estacao, modo = "Doca")]), by = "ponto")
mp <- w1[order(min)][, .SD[1], by = .(campus, modo)]
o <- cp[match(mp$campus, id)]; d <- alvo[match(mp$ponto, id)]
it <- as.data.table(detailed_itineraries(net, origins = o, destinations = d, mode = "WALK", walk_speed = 4.8, max_walk_time = 60L,
                    max_trip_duration = 60L, departure_datetime = dt, shortest_path = TRUE, all_to_all = FALSE, drop_geometry = TRUE, progress = FALSE))
mp <- merge(mp, unique(it[, .(campus = from_id, ponto = to_id, dist_m = total_distance)], by = c("campus", "ponto")), by = c("campus", "ponto"), all.x = TRUE)
fwrite(mp, file.path(out, "mais_proximas.csv"))
cat("ok", nrow(w), nrow(mp), "\n"); stop_r5(net)
