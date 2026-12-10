# 30/11 (victor): bike não trafega em vias com velocidade regulamentada ≥ 70 km/h (ou motorway/trunk sem marcação), por segurança do
# usuário modelado; o roteador busca vias paralelas (ciclovias e ruas locais). Como o cenário de LTS do r5r (new_lts) desativa o
# relevo (issue #555), o efeito é medido por diferença em duas matrizes SEM relevo e somado à matriz COM relevo:
#   A (plana, tudo permitido): todas as vias LTS 4 → LTS 3, max_lts = 3;   B (plana, vias rápidas proibidas): idem, vias rápidas LTS 4.
#   Δ = B − A (≥ 0); pedal final = pedal com relevo (bike_docas.csv) + Δ; pares acima de 15 min deixam de valer.
# Nas vias rápidas, se houver calçada (foot), o r5r permite empurrar a bike a pé; o menor tempo escolhe entre empurrar e desviar.
# Saída: <rede>/bike_docas_vias_rapidas.csv e bike_delta_vias_rapidas.csv
options(java.parameters = "-Xmx4G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table)})
p3 <- "outputs/rio_proposta/consolidado_2026-11-25/roteamento_p3"; root <- file.path(p3, Sys.getenv("P3_REDE", "rede_p3s_com_exec"))  # 04/12: rede por variavel (rede_p3s_ac_com_exec)
lts <- as.data.table(readRDS(file.path(p3, "arestas_lts.rds")))
rap <- unique(fread(file.path(p3, Sys.getenv("P3_VIAS", if (grepl("_acv?_", root)) "vias_rapidas_regra.csv" else "vias_rapidas_osm.csv")))$osm_id)  # 04/12: regra geral na rede ac
todas4 <- unique(lts[bicycle_lts == 4, osm_id])
A <- data.table(osm_id = as.numeric(todas4), lts = 3L)
B <- rbind(data.table(osm_id = as.numeric(setdiff(todas4, rap)), lts = 3L), data.table(osm_id = as.numeric(rap), lts = 4L))
docas <- fread("outputs/rio_proposta/piloto_800x8/docas_20261112_1640.csv")[is_installed == TRUE, .(id, lon, lat)]
net <- setup_r5(root, verbose = FALSE, elevation = "TOBLER")
m <- function(nl) as.data.table(travel_time_matrix(net, origins = docas, destinations = docas, mode = "BICYCLE", bike_speed = 12, max_lts = 3L, new_lts = nl,
       max_bike_time = 30L, max_trip_duration = 30L, departure_datetime = as.POSIXct("2026-11-12 08:00:00", tz = "America/Sao_Paulo"),
       time_window = 1L, percentiles = 50L, n_threads = 4L, progress = FALSE))
a <- m(A); b <- m(B)
d <- merge(a, b, by = c("from_id", "to_id"), all.x = TRUE, suffixes = c("_a", "_b"))
d[, delta := fifelse(is.finite(travel_time_p50_b), pmax(travel_time_p50_b - travel_time_p50_a, 0), 999)]
fwrite(d, file.path(root, "bike_delta_vias_rapidas.csv"))
bd <- fread(file.path(root, "bike_docas.csv"))
bd <- merge(bd, d[, .(from_id, to_id, delta)], by = c("from_id", "to_id"), all.x = TRUE)
bd[, travel_time_p50 := travel_time_p50 + fcoalesce(delta, 0)][, delta := NULL]
fwrite(bd[travel_time_p50 <= 15], file.path(root, "bike_docas_vias_rapidas.csv"))
message("OK pares A=", nrow(a), " com delta>0: ", d[delta > 0 & travel_time_p50_a <= 15, .N])
stop_r5(net)
