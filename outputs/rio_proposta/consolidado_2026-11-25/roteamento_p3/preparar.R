# P3 — preparação com a rede com relevo. Uso: Rscript preparar.R <rede> (rede_mde_sem_exec | rede_mde_com_exec)
# Saídas em roteamento_p3/<rede>/: caminhada_pre.csv (origem/prédio → doca ≤ 10 min), caminhada_pos.csv (doca → origem/prédio
# ≤ 15 min), bike_docas.csv (doca → doca, 5–15 min, com relevo), caminhada_direta.csv (≤ 20 min) e refs_BASE/ refs_FLEX/
# (última partida do C1 que chega à portaria até 08h: BASE = 15 min a pé e 3 embarques; FLEX = 20 min e 4 embarques).
args <- commandArgs(trailingOnly = TRUE); rede <- if (length(args)) args[1] else "rede_p3s_com_exec"
options(java.parameters = "-Xmx4G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table)})
setDTthreads(4)
bank <- "outputs/rio_proposta/banco_analitico"; cons <- "outputs/rio_proposta/consolidado_2026-11-25"
p3 <- file.path(cons, "roteamento_p3"); out <- file.path(p3, rede); netdir <- file.path(p3, rede)
day <- "2026-11-12"; tz <- "America/Sao_Paulo"; workers <- 3L
orig <- fread(file.path(cons, "amostra_cenarios_cnefe_2026-11-25.csv"))[, .(id, lat, lon, cenario)]
pares <- fread(file.path(cons, "pares_cenarios_2026-11-25.csv"))
acessos <- fread(file.path(bank, "universo_v2/pontos_roteamento.csv"), encoding = "UTF-8")
camp <- acessos[, .(id, lat, lon)]
docas <- fread("outputs/rio_proposta/piloto_800x8/docas_20261112_1640.csv")[is_installed == TRUE, .(id, lon, lat)]
pts <- rbind(orig[, .(id, lat, lon)], camp)
net <- setup_r5(netdir, verbose = FALSE, elevation = "TOBLER")
data_hora <- function(s) as.POSIXct(paste(day, "00:00:00"), tz = tz) + s
gravar <- function(x, nome) { tmp <- paste0(nome, ".tmp"); fwrite(x, tmp); stopifnot(file.rename(tmp, nome)) }
ttm <- function(a, b, modo, limite) {
  z <- as.data.table(travel_time_matrix(net, origins = a, destinations = b, mode = modo, walk_speed = 4.8, bike_speed = 12, max_lts = 4L,
       max_walk_time = limite, max_bike_time = limite, max_trip_duration = limite, departure_datetime = data_hora(28800L),
       time_window = 1L, percentiles = 50L, n_threads = workers, progress = FALSE))
  if (nrow(z) && all(z$from_id %in% b$id) && all(z$to_id %in% a$id) && !identical(a, b)) setnames(z, c("from_id", "to_id"), c("to_id", "from_id"))
  z[is.finite(travel_time_p50) & travel_time_p50 <= limite]
}
f <- file.path(out, "caminhada_pre.csv"); if (!file.exists(f)) gravar(ttm(pts, docas, "WALK", 10L), f)
f <- file.path(out, "caminhada_pos.csv"); if (!file.exists(f)) gravar(ttm(docas, pts, "WALK", 15L), f)
f <- file.path(out, "bike_docas.csv"); if (!file.exists(f)) gravar(ttm(docas, docas, "BICYCLE", 15L), f)
f <- file.path(out, "caminhada_direta.csv")
if (!file.exists(f)) gravar(rbind(ttm(orig[, .(id, lat, lon)], camp, "WALK", 20L)[, sentido := "ida"], ttm(camp, orig[, .(id, lat, lon)], "WALK", 20L)[, sentido := "volta"]), f)
message("MATRIZES OK")
pares_ida <- unique(pares[sentido == "ida", .(origem, destino)])
setorder(orig, cenario, id)
for (tp in strsplit(Sys.getenv("P3_TP", "TEC"), ",")[[1]]) {
  lim <- switch(tp, BASE = c(15L, 3L), FLEX = c(20L, 4L), TEC = c(20L, 4L))
  lots <- file.path(out, paste0("refs_", tp)); dir.create(lots, showWarnings = FALSE)
  for (interno in sort(unique(acessos$tempo_interno_s))) {
    grupo <- acessos[tempo_interno_s == interno, id]
    for (k in seq(1L, nrow(orig), by = 40L)) {
      location <- file.path(lots, sprintf("refs_%03d_%03d.csv", interno, k)); if (file.exists(location)) next
      p <- orig[k:min(k + 39L, nrow(orig)), .(id, lat, lon)]
      alvo <- camp[id %in% intersect(grupo, pares_ida[origem %in% p$id, destino])]
      z <- data.table(from_id = character(), to_id = character(), hora_s = integer())
      if (nrow(alvo)) {
        r <- as.data.table(arrival_travel_time_matrix(net, origins = p, destinations = alvo, mode = c("WALK", "TRANSIT"),
             arrival_datetime = data_hora(28800L - interno), breakdown = TRUE, max_walk_time = lim[1], max_trip_duration = 210L,
             walk_speed = 4.8, max_rides = lim[2], max_lts = 4L, n_threads = workers, progress = FALSE))
        if (nrow(r)) {
          r <- r[n_rides >= 1L & is.finite(total_time)]
          r[, hora_s := as.integer(as.numeric(difftime(as.POSIXct(paste(day, departure_time), tz = tz), data_hora(0L), units = "secs")))]
          r <- r[is.finite(hora_s) & hora_s + total_time * 60 + interno <= 28800.01]
          setorder(r, from_id, to_id, -hora_s, total_time, n_rides, routes)
          r <- merge(r[, .SD[1L], by = .(from_id, to_id)], pares_ida, by.x = c("from_id", "to_id"), by.y = c("origem", "destino"))
          z <- r[, .(from_id, to_id, hora_s)]
        }
      }
      gravar(z, location)
      message("REFS ", tp, " interno=", interno, " lote=", k, " pares=", nrow(z))
    }
  }
}
stop_r5(net)
message("PREPARACAO OK")
