# 11/12/2026: diagnóstico das caminhadas da Fig. 7 (rev9). Exporta as arestas da rede de ruas do R5 (a mesma usada por 02_extrair_fig7_v9.R,
# rede_p3s_com_exec) e da rede com regras de acesso (rede_p3s_ac_com_exec), com as permissões de caminhada e bicicleta, no entorno dos 4 casos.
# Também exporta as linhas OSM (driver OSM do GDAL) no mesmo entorno, com a etiqueta highway e as demais etiquetas. Só leitura das redes.
options(java.parameters = "-Xmx4G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })
suppressPackageStartupMessages({library(r5r); library(data.table); library(sf)})
cons <- "outputs/rio_proposta/consolidado_2026-11-25"
out <- file.path(cons, "roteamento_p3/exemplos_kml_p3_v9_2026-12-10_destinos")
rua <- fread(file.path(out, "rua.csv"))
g <- st_as_sf(rua, wkt = "wkt", crs = 4326)
caixas <- do.call(rbind, lapply(split(g, g$ex_id), function(x) {
  b <- st_bbox(st_transform(x, 31983)); b[1:2] <- b[1:2] - 400; b[3:4] <- b[3:4] + 400
  st_sf(ex_id = x$ex_id[1], geometry = st_as_sfc(b))
}))
caixa_ll <- st_transform(st_union(caixas), 4326)
for (rede in c("rede_p3s_com_exec", "rede_p3s_ac_com_exec")) {
  net <- setup_r5(file.path(cons, "roteamento_p3", rede), verbose = FALSE)
  sn <- street_network_to_sf(net)
  e <- sn$edges[lengths(st_intersects(sn$edges, caixa_ll)) > 0, ]
  st_write(st_transform(e, 31983), file.path(out, "diag_arestas_r5.gpkg"), layer = rede, delete_layer = TRUE, quiet = TRUE)
  message(rede, ": ", nrow(e), " arestas; colunas ", paste(names(e), collapse = ","))
  stop_r5(net)
}
osm <- st_read(file.path(cons, "roteamento_p3/rede_p3s_com_exec/rio.osm.pbf"), layer = "lines", quiet = TRUE,
               wkt_filter = st_as_text(caixa_ll))
osm <- osm[!is.na(osm$highway), ]
st_write(st_transform(osm, 31983), file.path(out, "diag_arestas_r5.gpkg"), layer = "osm_lines", delete_layer = TRUE, quiet = TRUE)
message("osm_lines: ", nrow(osm))
