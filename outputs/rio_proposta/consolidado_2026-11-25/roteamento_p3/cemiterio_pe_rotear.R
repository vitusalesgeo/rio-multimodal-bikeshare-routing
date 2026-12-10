# 30/11: geometria a pé (menor caminho, rede com relevo) dos pedidos de cemiterio_pe_pedidos.csv → cemiterio_pe_rotas.gpkg
options(java.parameters = "-Xmx4G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table); library(sf)})
bank <- "outputs/rio_proposta/banco_analitico"; cons <- "outputs/rio_proposta/consolidado_2026-11-25"; p3 <- file.path(cons, "roteamento_p3")
ped <- fread(file.path(p3, "cemiterio_pe_pedidos.csv"), colClasses = c(a = "character", b = "character"))
st <- fread(file.path(p3, "stops_corrigido.txt"), colClasses = list(character = "stop_id"))[, .(id = stop_id, lat = stop_lat, lon = stop_lon)]
pts <- unique(rbind(fread(file.path(cons, "amostra_cenarios_cnefe_2026-11-25.csv"))[, .(id, lat, lon)],
                    fread(file.path(bank, "universo_v2/pontos_roteamento.csv"), encoding = "UTF-8")[, .(id, lat, lon)], st), by = "id"); setkey(pts, id)
ped <- ped[a %in% pts$id & b %in% pts$id]
net <- setup_r5(file.path(p3, "rede_p3s_com_exec"), verbose = FALSE, elevation = "TOBLER")
res <- list()
for (k in seq(1, nrow(ped), by = 2000)) {
  s <- ped[k:min(k + 1999, nrow(ped))]
  z <- detailed_itineraries(net, origins = pts[s$a], destinations = pts[s$b], mode = "WALK", departure_datetime = as.POSIXct("2026-11-12 07:00:00", tz = "America/Sao_Paulo"),
         walk_speed = 4.8, max_walk_time = 40L, max_trip_duration = 45L, shortest_path = TRUE, all_to_all = FALSE, n_threads = 6L, progress = FALSE)
  res[[length(res) + 1]] <- z[, c("from_id", "to_id", "total_duration")]
  message("lote ", k)
}
st_write(do.call(rbind, res), file.path(p3, "cemiterio_pe_rotas.gpkg"), layer = "rotas", delete_dsn = TRUE, quiet = TRUE)
message("OK")
stop_r5(net)
