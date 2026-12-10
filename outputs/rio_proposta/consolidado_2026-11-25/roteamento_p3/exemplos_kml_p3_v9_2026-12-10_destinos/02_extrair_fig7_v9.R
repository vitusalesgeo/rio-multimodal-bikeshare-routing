# 10/12/2026 v9: os 4 casos (destinos distintos).
# 10/12/2026: cópia de exemplos_kml_p3/02_extrair.R para a Fig. 7 rev2 (os 4 casos da v9, O0395 -> P07 volta).
# P3 (26/11): cópia de roteamento_p1/exemplos_kml_v3/02_extrair.R apontando para a rede rede_p3s_com_exec (FABDEM suavizado, conectores).
# Geometrias dos exemplos v2 (generaliza exemplos_kml/02_extrair_geometrias.R para N casos, ida e volta, C2 elegível
# ou bruto e a alternativa só caminhada + bike "B"). TP pelo mesmo RAPTOR da matriz (Piloto15PathExporter, só leitura);
# rua por detailed_itineraries (o corte das arestas das pontas é feito no 03_montar_kml.py).
options(java.parameters = "-Xmx3G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table); library(rJava); library(sf)})
bank <- "outputs/rio_proposta/banco_analitico"; cons <- "outputs/rio_proposta/consolidado_2026-11-25"
out <- file.path(cons, "roteamento_p3/exemplos_kml_p3_v9_2026-12-10_destinos")
ex <- fread(file.path(out, "exemplos.csv"), colClasses = list(character = c("pattern_c2")))  # 10/12: os 4 casos da v9
zipf <- file.path(cons, "roteamento_p3/rede_p3s_com_exec/rio_integrado_novembro_2026_conectores.zip")
d <- file.path(tempdir(), "gtfs_ex_p3"); dir.create(d, showWarnings = FALSE); unzip(zipf, files = "stops.txt", exdir = d)
stops <- fread(file.path(d, "stops.txt"), colClasses = list(character = "stop_id"))[, .(id = stop_id, lat = stop_lat, lon = stop_lon)]
pts <- rbind(fread(file.path(cons, "amostra_cenarios_cnefe_2026-11-25.csv"))[, .(id, lat, lon)],
             fread(file.path(bank, "universo_v2/pontos_roteamento.csv"), encoding = "UTF-8")[, .(id, lat, lon)],
             fread("outputs/rio_proposta/piloto_800x8/docas_20261112_1640.csv")[, .(id, lat, lon)], stops)
pts <- unique(pts, by = "id"); setkey(pts, id)
net <- setup_r5(file.path(cons, "roteamento_p3/rede_p3s_com_exec"), verbose = FALSE, elevation = "TOBLER")
.jaddClassPath(normalizePath(file.path(cons, "roteamento_p3/java_exportador")))
clock <- function(s) sprintf("%02d:%02d:%02d", s %/% 3600L, (s %/% 60L) %% 60L, s %% 60L)
legs <- list(); falhas <- list()
add_leg <- function(id, cc, ordem, a, b, modo) legs[[length(legs) + 1L]] <<- data.table(ex_id = id, c = cc, ordem = ordem, a = a, b = b, modo = modo)
nz <- function(v) !is.na(v) && nzchar(v)
for (i in seq_len(nrow(ex))) {
  r <- ex[i]
  alts <- if (nz(r$c2_var)) c("C1", "C2") else "C1"
  for (cc in alts) {
    from <- if (cc == "C1") r$tp_c1_from else r$tp_c2_from
    to <- if (cc == "C1") r$tp_c1_to else r$tp_c2_to
    s <- if (cc == "C1") r$tp_c1_s else r$tp_c2_s
    rotas_alvo <- if (cc == "C1") r$routes_c1 else r$routes_c2
    a <- pts[from]; b <- pts[to]
    k_rides <- length(strsplit(rotas_alvo, "|", fixed = TRUE)[[1]])
    wl <- if (cc == "C1" && "walk_lim_c1" %in% names(r) && !is.na(r$walk_lim_c1)) r$walk_lim_c1 else if (cc == "C2" && "walk_lim_c2" %in% names(r) && !is.na(r$walk_lim_c2)) r$walk_lim_c2 else 20L
    exporter <- .jnew("ExportadorP3", net@jcore, as.integer(k_rides), as.integer(wl))
    csv <- .jcall(exporter, "S", "extract", a$id, a$lat, a$lon, b$id, b$lat, b$lon, "2026-11-12", clock(s))
    shapes <- .jcall(exporter, "S", "shapes")
    tp <- fread(text = csv, colClasses = list(character = c("route_id", "board_stop_id", "alight_stop_id")))
    sh <- fread(text = shapes)
    seqs <- tp[departure_sec == s, .(seq_rotas = paste(route_id, collapse = "|"), total = total_sec[1]), by = path_id]
    alvo <- seqs[seq_rotas == rotas_alvo][order(total)][1]
    if (is.na(alvo$path_id)) { falhas[[length(falhas) + 1L]] <- data.table(ex_id = r$ex_id, c = cc, rotas = rotas_alvo); message("FALHA ", r$ex_id, " ", cc); next }
    tp <- tp[path_id == alvo$path_id]; sh <- sh[path_id == alvo$path_id]
    fwrite(tp, file.path(out, sprintf("tp_%s_%s.csv", r$ex_id, cc))); fwrite(sh, file.path(out, sprintf("shapes_%s_%s.csv", r$ex_id, cc)))
    k <- 0L
    if (cc == "C2" && r$pattern_c2 %in% c("10", "11")) { add_leg(r$ex_id, cc, k <- k + 1L, r$o, r$ret1_c2, "WALK"); add_leg(r$ex_id, cc, k <- k + 1L, r$ret1_c2, r$dev1_c2, "BICYCLE") }
    add_leg(r$ex_id, cc, k <- k + 1L, from, tp$board_stop_id[1], "WALK")
    if (nrow(tp) > 1L) for (j in 2:nrow(tp)) if (tp$alight_stop_id[j - 1L] != tp$board_stop_id[j]) add_leg(r$ex_id, cc, k <- k + 1L, tp$alight_stop_id[j - 1L], tp$board_stop_id[j], "WALK")
    add_leg(r$ex_id, cc, k <- k + 1L, tp$alight_stop_id[nrow(tp)], to, "WALK")
    if (cc == "C2" && r$pattern_c2 %in% c("01", "11")) { add_leg(r$ex_id, cc, k <- k + 1L, r$ret2_c2, r$dev2_c2, "BICYCLE"); add_leg(r$ex_id, cc, k <- k + 1L, r$dev2_c2, r$d, "WALK") }
    message("TP ", r$ex_id, " ", cc, " ", rotas_alvo, " total_s=", alvo$total)
  }
  if (nz(r$ret_30)) { add_leg(r$ex_id, "B", 1L, r$o, r$ret_30, "WALK"); add_leg(r$ex_id, "B", 2L, r$ret_30, r$dev_30, "BICYCLE"); add_leg(r$ex_id, "B", 3L, r$dev_30, r$d, "WALK") }
}
legs <- rbindlist(legs)
# 30/11: pedal desenhado sem vias rápidas (mesmo cenário de bike_docas_vias_rapidas.R; geometria apenas, sem relevo)
lts_e <- data.table::as.data.table(readRDS(file.path(cons, "roteamento_p3/arestas_lts.rds"))); rap <- unique(fread(file.path(cons, "roteamento_p3/vias_rapidas_osm.csv"))$osm_id)
nl_bike <- rbind(data.table(osm_id = as.numeric(setdiff(unique(lts_e[bicycle_lts == 4, osm_id]), rap)), lts = 3L), data.table(osm_id = as.numeric(rap), lts = 4L))
geo <- vector("list", nrow(legs))
for (i in seq_len(nrow(legs))) {
  l <- legs[i]; a <- pts[l$a]; b <- pts[l$b]
  z <- tryCatch(detailed_itineraries(net, origins = a, destinations = b, mode = l$modo,
        departure_datetime = as.POSIXct("2026-11-12 07:00:00", tz = "America/Sao_Paulo"), time_window = 1L,
        max_walk_time = 30L, max_bike_time = 45L, max_trip_duration = 50L, walk_speed = 4.8, bike_speed = 12,
        max_lts = if (l$modo == "BICYCLE") 3L else 4L, new_lts = if (l$modo == "BICYCLE") nl_bike else NULL, shortest_path = TRUE, n_threads = 2L, progress = FALSE), error = function(e) NULL)
  ok <- !is.null(z) && nrow(z)
  geo[[i]] <- cbind(l, data.table(duracao_min = if (ok) z$segment_duration[1] else NA_real_, reta = !ok,
                    wkt = if (ok) st_as_text(st_geometry(z)[1]) else sprintf("LINESTRING (%f %f, %f %f)", a$lon, a$lat, b$lon, b$lat)))
}
fwrite(rbindlist(geo), file.path(out, "rua.csv"))
if (length(falhas)) fwrite(rbindlist(falhas), file.path(out, "falhas_tp.csv"))
stop_r5(net)
message("GEOMETRIAS OK falhas=", length(falhas))
