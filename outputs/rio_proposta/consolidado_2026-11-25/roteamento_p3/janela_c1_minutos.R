# P3 — ida, versão 2 da janela do C1 (26/11): grava TODOS os minutos de partida em [ref − 45 min, ref] (não só o de menor porta a porta),
# para que a escolha da partida pese também a antecedência da chegada (custo = porta + μ·(08h − chegada)) no pós-processamento.
# Motivo: com o menor porta a porta puro, o C1 "melhor" chegava a sair 44 min antes e chegar 50 min antes das 08h (O0011 → P07).
# Mesmos limites do TEC (20 min por trecho a pé, até 4 embarques, 4,8 km/h, TOBLER). Preserva a versão 1 (janela_c1/, janela_c1_TEC.csv).
# Saída: <rede>/janela_c1_minutos/ e <rede>/janela_c1_minutos_TEC.csv
args <- commandArgs(trailingOnly = TRUE)
rede <- if (length(args) >= 1) args[1] else "rede_p3s_com_exec"; JANELA <- if (length(args) >= 2) as.integer(args[2]) else 45L
options(java.parameters = "-Xmx4G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table)})
bank <- "outputs/rio_proposta/banco_analitico"; cons <- "outputs/rio_proposta/consolidado_2026-11-25"
p3 <- file.path(cons, "roteamento_p3"); root <- file.path(p3, rede)
day <- "2026-11-12"; tz <- "America/Sao_Paulo"
data_hora <- function(s) as.POSIXct(paste(day, "00:00:00"), tz = tz) + s
orig <- fread(Sys.getenv("P3_AMOSTRA", file.path(cons, "amostra_cenarios_cnefe_2026-11-25.csv")))[, .(id, lat, lon)]  # 03/12: P3_AMOSTRA (O0069 no píer)
acessos <- fread(file.path(bank, "universo_v2/pontos_roteamento.csv"), encoding = "UTF-8")
camp <- acessos[, .(id, lat, lon)]
refs <- rbindlist(lapply(list.files(file.path(root, "refs_TEC"), full.names = TRUE), fread, colClasses = c(hora_s = "integer")))
refs <- merge(refs, acessos[, .(to_id = id, tempo_interno_s)], by = "to_id")
# 30/11: 3º argumento opcional = CSV com a coluna "origem" (só essas residências; ex.: casos_jardim_botanico.csv na rede jb)
if (length(args) >= 3) refs <- refs[from_id %in% fread(args[3])$origem]
lots <- file.path(root, "janela_c1_minutos"); dir.create(lots, showWarnings = FALSE)
net <- setup_r5(root, verbose = FALSE, elevation = "TOBLER")
ids <- sort(unique(refs$from_id))
for (k in seq(1L, length(ids), by = 20L)) {
  f <- file.path(lots, sprintf("minutos_%04d.csv", k)); if (file.exists(f)) next
  out <- rbindlist(lapply(ids[k:min(k + 19L, length(ids))], function(oid) {
    rr <- refs[from_id == oid]
    ini <- min(rr$hora_s) - JANELA * 60L; fim <- max(rr$hora_s)
    x <- as.data.table(expanded_travel_time_matrix(net, origins = orig[id %in% rr$from_id], destinations = camp[id %in% rr$to_id],
           mode = c("WALK", "TRANSIT"), departure_datetime = data_hora(ini), time_window = as.integer((fim - ini) / 60) + 1L,
           breakdown = TRUE, max_walk_time = 20L, max_trip_duration = 210L, walk_speed = 4.8, max_rides = 4L, max_lts = 4L,
           draws_per_minute = 1L, n_threads = 4L, progress = FALSE))
    if (!nrow(x)) return(NULL)
    x[, partida_s := as.integer(as.numeric(difftime(as.POSIXct(paste(day, departure_time), tz = tz), data_hora(0L), units = "secs")))]
    x <- merge(x, rr, by = c("from_id", "to_id"))
    x <- x[partida_s <= hora_s & partida_s >= hora_s - JANELA * 60L & is.finite(total_time) & n_rides >= 1L]
    x[, porta_s := total_time * 60L + tempo_interno_s]
    x <- x[partida_s + porta_s <= 28800L + 30L]
    x[, .(from_id, to_id, ref_s = hora_s, partida_s, porta_s, routes, n_rides, caminhada_min = access_time + transfer_time + egress_time)]
  }))
  tmp <- paste0(f, ".tmp"); fwrite(out, tmp); stopifnot(file.rename(tmp, f))
  message("MINUTOS lote=", k, " linhas=", nrow(out), " ", format(Sys.time(), "%H:%M:%S"))
}
res <- rbindlist(lapply(list.files(lots, "^minutos_.*csv$", full.names = TRUE), fread))
fwrite(res, file.path(root, "janela_c1_minutos_TEC.csv"))
stop_r5(net)
message("MINUTOS OK ", nrow(res))
