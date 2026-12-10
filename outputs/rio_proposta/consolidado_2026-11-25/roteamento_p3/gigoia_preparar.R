# O0069 na Ilha da Gigóia (victor, 03/12/2026: "vamos considerá-la, justamente nesse contexto do barco").
# A ilha não tem ponte; o R5 descarta as ruas dela e encaixa o ponto 266 m fora. O roteamento da O0069 passa a partir do píer do
# continente (amostra_cenarios_cnefe_2026-11-25_gigoia.csv) e o pós-processamento soma o acesso fixo na ilha (gigoia_acesso.json).
# Este script prepara rede_p3s_gigoia_com_exec (rede igual à rede_p3s_com_exec, por links): matrizes de caminhada com as linhas da
# O0069 refeitas a partir do píer, partidas de referência da ida (refs_TEC) só da O0069 e a lista de casos (20 pares).
options(java.parameters = "-Xmx4G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table); library(jsonlite)})
bank <- "outputs/rio_proposta/banco_analitico"; cons <- "outputs/rio_proposta/consolidado_2026-11-25"
p3 <- file.path(cons, "roteamento_p3"); G <- file.path(p3, "rede_p3s_gigoia_com_exec"); R0 <- file.path(p3, "rede_p3s_com_exec")
day <- "2026-11-12"; tz <- "America/Sao_Paulo"; OID <- "O0069"
data_hora <- function(s) as.POSIXct(paste(day, "00:00:00"), tz = tz) + s
orig_g <- fread(file.path(p3, "amostra_cenarios_cnefe_2026-11-25_gigoia.csv"))[id == OID, .(id, lat, lon)]
orig_0 <- fread(file.path(cons, "amostra_cenarios_cnefe_2026-11-25.csv"))[id == OID, .(id, lat, lon)]
pier_ilha <- data.table(id = "pier_ilha", lat = -23.005423, lon = -43.309271)
pares <- fread(file.path(cons, "pares_cenarios_2026-11-25.csv"))[origem == OID]
acessos <- fread(file.path(bank, "universo_v2/pontos_roteamento.csv"), encoding = "UTF-8"); camp <- acessos[, .(id, lat, lon)]
docas <- fread("outputs/rio_proposta/piloto_800x8/docas_20261112_1640.csv")[is_installed == TRUE, .(id, lon, lat)]
net <- setup_r5(G, verbose = FALSE, elevation = "TOBLER")
ttm <- function(a, b, limite) as.data.table(travel_time_matrix(net, origins = a, destinations = b, mode = "WALK", walk_speed = 4.8, max_walk_time = limite,
         max_trip_duration = limite, departure_datetime = data_hora(28800L), time_window = 1L, percentiles = 50L, n_threads = 3L, progress = FALSE))[is.finite(travel_time_p50) & travel_time_p50 <= limite]
# caminhada até/de docas: linhas da O0069 refeitas a partir do píer; demais linhas iguais às da rede de referência
pre <- fread(file.path(R0, "caminhada_pre.csv"))[from_id != OID]; pos <- fread(file.path(R0, "caminhada_pos.csv"))[to_id != OID]
pre_g <- ttm(orig_g, docas, 10L); pos_g <- ttm(docas, orig_g, 15L)
fwrite(rbind(pre, pre_g), file.path(G, "caminhada_pre.csv")); fwrite(rbind(pos, pos_g), file.path(G, "caminhada_pos.csv"))
# acesso na ilha: caminhada da residência ao píer da ilha. A ilha está podada na rede, então usa a distância em linha reta × 1,3 a 4,8 km/h
dist_m <- 6371000 * acos(sin(orig_0$lat * pi / 180) * sin(pier_ilha$lat * pi / 180) + cos(orig_0$lat * pi / 180) * cos(pier_ilha$lat * pi / 180) * cos((orig_0$lon - pier_ilha$lon) * pi / 180))
pe_ilha_min <- ceiling(dist_m * 1.3 / 80)
acesso <- list(residencia = OID, pier_continente = orig_g[, .(lat, lon)], dist_reta_m = round(dist_m), pe_ilha_min = pe_ilha_min,
               espera_min = 5, travessia_min = 5, acesso_total_min = pe_ilha_min + 10,
               premissas = "espera = metade do intervalo de 10 min (hipótese; sem quadro publicado); travessia 5 min (OSM duration=00:05, via 'Ilha da Gigóia'); caminhada na ilha = reta × 1,3 a 4,8 km/h")
write_json(acesso, file.path(p3, "gigoia_acesso.json"), auto_unbox = TRUE, pretty = TRUE)
# partidas de referência da ida (última partida do C1 que chega à portaria até 08h), como em preparar.R, a partir do píer.
# A chegada às 08h não muda; a saída de casa é a partida do píer menos o acesso na ilha (aplicado no pós-processamento).
dir.create(file.path(G, "refs_TEC"), showWarnings = FALSE)
z <- rbindlist(lapply(sort(unique(acessos$tempo_interno_s)), function(interno) {
  alvo <- camp[id %in% intersect(acessos[tempo_interno_s == interno, id], pares[sentido == "ida", destino])]
  if (!nrow(alvo)) return(NULL)
  r <- as.data.table(arrival_travel_time_matrix(net, origins = orig_g, destinations = alvo, mode = c("WALK", "TRANSIT"),
       arrival_datetime = data_hora(28800L - interno), breakdown = TRUE, max_walk_time = 20L, max_trip_duration = 210L,
       walk_speed = 4.8, max_rides = 4L, max_lts = 4L, n_threads = 3L, progress = FALSE))
  r <- r[n_rides >= 1L & is.finite(total_time)]
  r[, hora_s := as.integer(as.numeric(difftime(as.POSIXct(paste(day, departure_time), tz = tz), data_hora(0L), units = "secs")))]
  r <- r[is.finite(hora_s) & hora_s + total_time * 60 + interno <= 28800.01]
  setorder(r, from_id, to_id, -hora_s, total_time, n_rides, routes)
  r[, .SD[1L], by = .(from_id, to_id)][, .(from_id, to_id, hora_s)]
}))
fwrite(z, file.path(G, "refs_TEC", "refs_gigoia.csv"))
fwrite(pares[, .(origem, campus = destino, sentido, deslocamento_min = 0L)], file.path(p3, "casos_gigoia.csv"))
print(z); print(pre_g[order(travel_time_p50)][1:5]); print(acesso[c("dist_reta_m", "pe_ilha_min", "acesso_total_min")])
stop_r5(net); message("GIGOIA PREPARADA")
