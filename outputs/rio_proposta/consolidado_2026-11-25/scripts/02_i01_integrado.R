# I01 integrado — acessibilidade potencial à oferta programada de ônibus, BRT, metrô, trem e VLT.
#
# Mesmo método do I01 legado (quanta_codex/rio_gtfs_bikeitau/scripts/03_i01_acesso.R), trocando
# o GTFS só de ônibus/BRT pelo GTFS integrado de novembro/2026 e a rede pela network.dat integrada:
#   D(h,l)  = menor caminhada em rede (r5r, 4,8 km/h = 80 m/min) da H3 h a qualquer parada da linha l
#   OF(l)   = partidas programadas da linha l na quinta-feira 12/11/2026 (calendar + calendar_dates)
#   I01(h)  = soma_l OF(l) * (1 + D(h,l)/300)^(-1,5); log1p; min-max
# Também grava I01 só de média/alta capacidade (BRT, metrô, trem, VLT) e a caminhada mínima até
# uma parada/estação desses modos. Corte de caminhada: 120 min (igual ao legado).
# Não reconstrói a rede: setup_r5 reaproveita a network.dat existente.
#
# Uso (raiz do projeto): Rscript outputs/rio_proposta/consolidado_2026-11-25/scripts/02_i01_integrado.R

options(java.parameters = "-Xmx4G")  # 6G falhou por falta de paginação nesta máquina
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot",
           R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table); })
setDTthreads(4)

BETA <- 1.5; MAX_WALK <- 120L; M_POR_MIN <- 80; DIA <- "20261112"
bank <- "outputs/rio_proposta/banco_analitico"
cons <- "outputs/rio_proposta/consolidado_2026-11-25"
out <- file.path(cons, "i01_integrado"); dir.create(out, showWarnings = FALSE)
zipf <- file.path(bank, "oferta_novembro_2026/rede_integrada/rio_integrado_novembro_2026.zip")

d <- file.path(tempdir(), "gtfs_i01_int"); dir.create(d, showWarnings = FALSE)
unzip(zipf, files = c("trips.txt", "stop_times.txt", "stops.txt", "routes.txt", "calendar.txt", "calendar_dates.txt"), exdir = d)
cc <- list(character = c("trip_id", "stop_id", "route_id", "service_id"))
cal <- fread(file.path(d, "calendar.txt"), colClasses = list(character = "service_id"))
cd <- fread(file.path(d, "calendar_dates.txt"), colClasses = list(character = c("service_id", "date")))
ativos <- cal[thursday == 1 & as.character(start_date) <= DIA & as.character(end_date) >= DIA, service_id]
ativos <- setdiff(union(ativos, cd[date == DIA & exception_type == 1, service_id]), cd[date == DIA & exception_type == 2, service_id])
routes <- fread(file.path(d, "routes.txt"), colClasses = list(character = "route_id"))[, .(route_id, route_type)]
tr <- fread(file.path(d, "trips.txt"), colClasses = cc)[service_id %in% ativos]
st <- fread(file.path(d, "stop_times.txt"), colClasses = cc, select = c("trip_id", "stop_id"))
stops <- fread(file.path(d, "stops.txt"), colClasses = cc)
of <- merge(tr[, .(OF = .N), by = route_id], routes, by = "route_id")
# média/alta capacidade: BRT (route_type 702 neste feed, 30 linhas MOBI-Rio), metrô (1), trem (2), VLT (0).
# route_type 3 = ônibus executivos/frescões; 700 = ônibus urbanos.
of[, alta_cap := route_type %in% c(0L, 1L, 2L, 702L)]
lp <- unique(merge(st[trip_id %in% tr$trip_id], tr[, .(trip_id, route_id)], by = "trip_id")[, .(stop_id, route_id)])
destinos <- stops[stop_id %in% lp$stop_id, .(id = stop_id, lat = stop_lat, lon = stop_lon)]
cat("servicos ativos:", length(ativos), " linhas com oferta:", nrow(of), " partidas:", sum(of$OF),
    " paradas:", nrow(destinos), "\n"); print(of[, .(linhas = .N, partidas = sum(OF)), by = route_type])

# pontos H3 exportados do banco consolidado (RSQLite não está instalado):
# python -c "import sqlite3,csv; ..." gera i01_integrado/h3_pontos.csv com id,lat,lon
h3 <- fread(file.path(out, "h3_pontos.csv"))
stopifnot(nrow(h3) == 36161)

t0 <- Sys.time()
mat <- file.path(out, "tempos_h3_linha_integrado.csv.gz")
if (file.exists(mat)) {  # reaproveita a matriz de caminhada já calculada
  cat("reaproveitando", mat, "\n")
  hl <- fread(mat, colClasses = list(character = c("route_id", "h3_index")))
} else {
net <- setup_r5(file.path(bank, "oferta_novembro_2026/rede_integrada"), verbose = FALSE)
lotes <- split(seq_len(nrow(h3)), ceiling(seq_len(nrow(h3)) / 1500))
res <- vector("list", length(lotes))
for (i in seq_along(lotes)) {
  tt <- travel_time_matrix(net, origins = h3[lotes[[i]]], destinations = destinos, mode = "WALK",
                           walk_speed = 4.8, max_walk_time = MAX_WALK, max_trip_duration = MAX_WALK,
                           departure_datetime = as.POSIXct("2026-11-12 08:00:00", tz = "America/Sao_Paulo"),
                           progress = FALSE, verbose = FALSE)
  if (nrow(tt) && tt$from_id[1] %in% destinos$id) setnames(tt, c("from_id", "to_id"), c("to_id", "from_id"))
  setnames(tt, c("from_id", "to_id", "travel_time_p50"), c("h3_index", "stop_id", "min"))
  res[[i]] <- merge(tt, lp, by = "stop_id", allow.cartesian = TRUE)[, .(min = min(min)), by = .(h3_index, route_id)]
  cat(sprintf("lote %d/%d (%.1f min)\n", i, length(lotes), as.numeric(difftime(Sys.time(), t0, units = "mins"))))
}
stop_r5(net)
hl <- merge(rbindlist(res), of, by = "route_id")
fwrite(hl, mat)
}
hl[, min := as.numeric(min)]
hl[, peso := OF * (1 + min * M_POR_MIN / 300)^(-BETA)]
norm <- function(x) { y <- log1p(x); (y - min(y)) / (max(y) - min(y)) }
i01 <- hl[, .(i01_bruto = sum(peso), n_linhas = .N, i01_altacap_bruto = sum(peso[alta_cap]),
              n_linhas_altacap = sum(alta_cap), caminhada_altacap_min = suppressWarnings(min(min[alta_cap]))),
          by = h3_index]
i01 <- merge(h3[, .(h3_index = id)], i01, by = "h3_index", all.x = TRUE)
i01[is.na(i01_bruto), `:=`(i01_bruto = 0, n_linhas = 0L, i01_altacap_bruto = 0, n_linhas_altacap = 0L)]
i01[!is.finite(caminhada_altacap_min), caminhada_altacap_min := NA_real_]
i01[, `:=`(i01_integrado_norm = norm(i01_bruto), i01_altacap_norm = norm(i01_altacap_bruto))]
fwrite(i01, file.path(out, "i01_h3_integrado.csv"))
writeLines(c(sprintf("data_oferta: %s", DIA), sprintf("servicos_ativos: %s", paste(ativos, collapse = ",")),
             sprintf("linhas: %d; partidas: %d; paradas: %d", nrow(of), sum(of$OF), nrow(destinos)),
             sprintf("corte_caminhada_min: %d; beta: %.1f; m_por_min: %d", MAX_WALK, BETA, M_POR_MIN),
             sprintf("h3: %d; sem_linha: %d; sem_altacap: %d", nrow(i01), i01[n_linhas == 0, .N], i01[n_linhas_altacap == 0, .N]),
             sprintf("duracao_min: %.1f", as.numeric(difftime(Sys.time(), t0, units = "mins"))),
             sprintf("executado_em: %s", format(Sys.time(), "%Y-%m-%dT%H:%M:%S%z"))),
           file.path(out, "parametros_execucao.txt"))
cat("ok\n")
