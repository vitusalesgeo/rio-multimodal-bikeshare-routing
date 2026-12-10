# P3 — caminhada direta (teto 40 min) para os pares de pontos de "ponte" listados em pontes_pedidos.csv (rede_p3s_com_exec).
options(java.parameters = "-Xmx4G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table)})
bank <- "outputs/rio_proposta/banco_analitico"; cons <- "outputs/rio_proposta/consolidado_2026-11-25"; p3 <- file.path(cons, "roteamento_p3")
suf <- if (length(commandArgs(trailingOnly = TRUE))) commandArgs(trailingOnly = TRUE)[1] else ""  # "_sem_exec" (27/11)
ped <- fread(file.path(p3, paste0("pontes_pedidos", suf, ".csv")), colClasses = "character")
st <- fread(file.path(p3, "stops_corrigido.txt"), colClasses = list(character = "stop_id"))[, .(id = stop_id, lat = stop_lat, lon = stop_lon)]
pts <- unique(rbind(fread(Sys.getenv("P3_AMOSTRA", file.path(cons, "amostra_cenarios_cnefe_2026-11-25.csv")))[, .(id, lat, lon)],
                    fread(file.path(bank, "universo_v2/pontos_roteamento.csv"), encoding = "UTF-8")[, .(id, lat, lon)],
                    fread("outputs/rio_proposta/piloto_800x8/docas_20261112_1640.csv")[, .(id, lat, lon)], st), by = "id")
# 30/11: malha com o Jardim Botânico fechado (mesmo PBF nas duas redes jb; a caminhada não depende do GTFS)
net <- setup_r5(file.path(p3, "rede_p3s_ac_com_exec"), verbose = FALSE, elevation = "TOBLER")  # 04/12: malha com as regras gerais de acesso (ida)
res <- rbindlist(lapply(split(ped, ped$a), function(g) {
  o <- pts[id == g$a[1]]; d <- pts[id %in% g$b]; if (!nrow(o) || !nrow(d)) return(NULL)
  as.data.table(travel_time_matrix(net, origins = o, destinations = d, mode = "WALK", walk_speed = 4.8, max_walk_time = 40L,
     max_trip_duration = 40L, departure_datetime = as.POSIXct("2026-11-12 07:00:00"), n_threads = 6L, progress = FALSE))
}))
fwrite(res, file.path(p3, paste0("pontes_caminhada", suf, ".csv")))
message("PONTES ", nrow(res), " de ", nrow(ped))
stop_r5(net)
