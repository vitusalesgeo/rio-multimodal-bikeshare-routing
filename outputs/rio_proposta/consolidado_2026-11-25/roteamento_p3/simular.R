# PASSADA 3 (ESPECIFICACAO_P3.md). Diferenças em relação à P2 (texto original abaixo):
#   - rede com relevo (TOBLER) em roteamento_p3/<rede> (--rede=rede_mde_sem_exec | rede_mde_com_exec);
#   - --tp=BASE (15 min a pé por trecho, 3 embarques) ou FLEX (20 min, 4 embarques), classe Java CaminhosP3;
#     referências de ida refs_<tp>/; matrizes de caminhada e pedal da própria rede;
#   - caminhos com reembarque na mesma linha são descartados (o próximo caminho do RAPTOR é usado);
#   - C1 com caminhada total (sem o interno) acima de 30 min é descartado em favor do próximo;
#   - grava, além do resultado, o conjunto de Pareto (tempo × embarques, até +10 min ou +20%) de C1 e de C2 em pareto_<hora>.csv.
#
# Roteamento P1 da amostra por cenário — simulação C1 / C2 (adaptado de universo_v2/simular_roteamento.R).
#
# Mesma lógica e mesmos parâmetros da v2 (classe Java CaminhosExpansao da expansão_800x8, R5 7.5.1, rede integrada
# de 12/11/2026, caminhada 4,8 km/h, até 10 min até a retirada e 15 min após a devolução, bike 12 km/h com 5–15 min,
# até 3 embarques, horizonte 210 min, triagem de candidatos idêntica). Diferenças:
#   - pares vêm de pares_cenarios (C1 em todos; C2 só onde rotear_c2 = 1);
#   - passada 1: só deslocamento 0 e perfil BSS_30_30, disponibilidade plena (presumida);
#     outros deslocamentos/perfis por argumento: --deslocamentos=-10,0,10 --perfis=BSS_30_30,BSS_60_60,BSS_120_30
#   - saídas em roteamento_p2/lotes/resultado_<hora>.csv; lotes existentes são reaproveitados.
# Uso (raiz): Rscript .../roteamento_p2/simular.R [--teste] [--threads=7] [--deslocamentos=0] [--perfis=BSS_30_30]

args <- commandArgs(trailingOnly = TRUE)
opt <- function(k, def) { v <- grep(paste0("^--", k, "="), args, value = TRUE); if (length(v)) sub("^[^=]+=", "", v) else def }
test <- "--teste" %in% args
threads <- as.integer(opt("threads", "7"))
desloc <- as.integer(strsplit(opt("deslocamentos", "0"), ",")[[1]])
perfis_sel <- strsplit(opt("perfis", "BSS_30_30"), ",")[[1]]
sentidos_sel <- strsplit(opt("sentido", "ida,volta"), ",")[[1]]
rede <- opt("rede", "rede_p3s_com_exec")
tp_modo <- opt("tp", "TEC"); stopifnot(tp_modo %in% c("BASE", "FLEX", "TEC", "R1", "R2", "R3", "W10", "W15", "E5", "E6"))
# TEC (referência P3, 26/11): limite técnico de 20 min a pé por trecho e 4 embarques; a escolha plausível é feita depois,
# sobre o Pareto gravado, por custo generalizado (penalidade por embarque) e pela verificação de "ponte".
lim_tp <- switch(tp_modo, BASE = c(15L, 3L), FLEX = c(20L, 4L), TEC = c(20L, 4L), R1 = c(20L, 1L), R2 = c(20L, 2L), R3 = c(20L, 3L),
                 W10 = c(10L, 4L), W15 = c(15L, 4L), E5 = c(20L, 5L), E6 = c(20L, 6L))  # E5 (08/12): sensibilidade com até 5 embarques  # W10/W15 (27/11): fronteira também na caminhada por trecho
# R1–R3 (26/11): mesma rede e limite de 20 min com no máximo k embarques; com a TEC (k = 4) formam a fronteira tempo × embarques
saida <- opt("saida", paste0("lotes_", tp_modo))  # cada rodada grava em sua própria pasta (evita colisão de horários)
options(java.parameters = "-Xmx4G")
Sys.setenv(JAVA_HOME = "C:/Program Files/Eclipse Adoptium/jdk-21.0.9.10-hotspot", R_USER_CACHE_DIR = normalizePath("work/r-cache"))
local({ lib <- Sys.getenv("R_LIBS_P3", "r_lib"); if (dir.exists(lib)) .libPaths(c(normalizePath(lib), .libPaths())) })  # bibliotecas R do projeto (ver README)
suppressPackageStartupMessages({library(r5r); library(data.table); library(rJava)})
setDTthreads(2L)

bank <- "outputs/rio_proposta/banco_analitico"
cons <- "outputs/rio_proposta/consolidado_2026-11-25"
root <- file.path(cons, "roteamento_p3", rede); batches <- file.path(root, saida); dir.create(batches, showWarnings = FALSE)
refdir <- file.path(root, paste0("refs_", if (grepl("^[RWE]", tp_modo)) "TEC" else tp_modo))  # R1–R3 usam a mesma partida de referência da TEC
legacy <- file.path(bank, "expansao_800x8")
# 03/12: --amostra=<csv> troca as coordenadas de roteamento (O0069 no píer da Gigóia); --refs_parcial=1 aceita refs só dos casos pedidos
orig <- fread(opt("amostra", file.path(cons, "amostra_cenarios_cnefe_2026-11-25.csv")))[, .(id, lat, lon)]
pares <- fread(file.path(cons, "pares_cenarios_2026-11-25.csv"))
acessos <- fread(file.path(bank, "universo_v2/pontos_roteamento.csv"), encoding = "UTF-8")
camp <- acessos[, .(id, lat, lon)]
dock <- fread("outputs/rio_proposta/piloto_800x8/docas_20261112_1640.csv")[is_installed == TRUE, .(id, lat, lon)]
points <- rbind(orig, camp, dock); setkey(points, id)
files <- list.files(refdir, "^refs_.*csv$", full.names = TRUE)
stopifnot(opt("refs_parcial", "0") == "1" || length(files) == ceiling(nrow(orig) / 40L) * uniqueN(acessos$tempo_interno_s))
ref <- rbindlist(lapply(files, fread))[, .(origem_res = from_id, campus = to_id, ref_s = hora_s)]
stopifnot(!anyDuplicated(ref[, .(origem_res, campus)]))

# P2: origens no domicílio CNEFE; o C2 é tentado em todos os pares (sem candidatos a pé ele simplesmente não aparece),
# e a viabilidade é recalculada na consolidação a partir das matrizes de caminhada do próprio ponto.
pares[, rotear_c2 := 1L]
cases <- pares[sentido %in% sentidos_sel, .(origem_res = origem, campus = destino, sentido, cenario, rotear_c2)]
casos_arq <- opt("casos", "")
if (nzchar(casos_arq)) {  # refino: lista explícita de (origem, campus, sentido, deslocamento_min)
  extra <- fread(casos_arq)[, .(origem_res = origem, campus, sentido, deslocamento_min = as.integer(deslocamento_min))]
  cases <- merge(cases, extra, by = c("origem_res", "campus", "sentido"))
} else {
  cases <- cases[, .(deslocamento_min = desloc), by = .(origem_res, campus, sentido, cenario, rotear_c2)]
}
setorder(cases, origem_res, campus, sentido, deslocamento_min)
cases[, job := .I]
cases <- merge(cases, ref, by = c("origem_res", "campus"), all.x = TRUE)
cases <- merge(cases, acessos[, .(campus = id, tempo_interno_s)], by = "campus")
cases[, tipo_referencia := fifelse(sentido == "volta", "VOLTA_1640", fifelse(is.na(ref_s), "IDA_EXPLORATORIA_0700", "IDA_C1_08H"))]
cases[, ref_s := fifelse(sentido == "volta", 60000L, fcoalesce(ref_s, 25200L))]
cases[, partida_s := ref_s + deslocamento_min * 60L]
cases[, interno_inicio_s := fifelse(sentido == "volta", tempo_interno_s, 0L)]
cases[, interno_fim_s := fifelse(sentido == "ida", tempo_interno_s, 0L)]
cases[, partida_urbana_s := partida_s + interno_inicio_s]
cases[, o := fifelse(sentido == "ida", origem_res, campus)]
cases[, d := fifelse(sentido == "ida", campus, origem_res)]
c2jobs <- cases[rotear_c2 == 1L, job]
profiles <- data.table(perfil = c("BSS_30_30", "BSS_60_60", "BSS_120_30"), op_s = c(60L, 120L, 150L))[perfil %in% perfis_sel]
stopifnot(nrow(profiles) == length(perfis_sel))

paths <- fread(file.path(root, opt("bike", "bike_docas.csv")))[  # --bike=bike_docas_lts3.csv: sensibilidade LTS (30/11)
  
  from_id != to_id & between(travel_time_p50, 5, 15), .(ret = from_id, dev = to_id, bike_s = 60L * travel_time_p50)]
pre <- fread(file.path(root, "caminhada_pre.csv"))[, .(o = from_id, ret = to_id, pe = 60L * travel_time_p50)]
pre <- merge(pre, paths, by = "ret", allow.cartesian = TRUE)[, base_s := pe + bike_s]
setorder(pre, o, dev, base_s, pe, ret)
pre <- pre[, .SD[1], by = .(o, dev, base_s)]
post <- fread(file.path(root, "caminhada_pos.csv"))[, .(dev = from_id, d = to_id, pe = 60L * travel_time_p50)]
post <- merge(post, paths, by = "dev", allow.cartesian = TRUE)[, base_s := pe + bike_s]
setorder(post, d, ret, base_s, pe, dev)
post <- post[, .SD[1], by = .(d, ret)]; setkey(post, d)

net <- setup_r5(root, verbose = FALSE, elevation = "TOBLER")
.jaddClassPath(normalizePath(file.path(cons, "roteamento_p3/java")))
router <- .jnew("CaminhosP3", net@jcore, threads, lim_tp[1], lim_tp[2])
descartes_mesma_linha <- 0L
clock <- function(s) sprintf("%02d:%02d:%02d", s %/% 3600L, (s %/% 60L) %% 60L, s %% 60L)
route <- function(from, to, seconds) {
  from <- points[unique(from)]; to <- points[unique(to)]
  a <- .jcall(router, "Lorg/ipea/r5r/RDataFrame;", "calculate", .jarray(from$id), .jarray(from$lat), .jarray(from$lon),
              .jarray(to$id), .jarray(to$lat), .jarray(to$lon), "2026-11-12", clock(seconds))
  strings <- c("from_id", "to_id", "routes", "first_board", "first_alight", "last_board", "last_alight", "ride_secs", "boards", "alights")
  ints <- c("total_s", "access_s", "wait_s", "ride_s", "transfer_s", "egress_s", "rides", "first_board_s", "first_alight_s", "last_board_s", "last_alight_s")
  out <- as.data.table(c(setNames(lapply(strings, function(k) .jcall(a, "[Ljava/lang/String;", "getStringColumn", k)), strings),
                         setNames(lapply(ints, function(k) .jcall(a, "[I", "getIntegerColumn", k)), ints)))
  out <- unique(out[rides >= 1 & total_s > 0])
  # reembarque na mesma linha (ex.: 476 | 476): descartado; o próximo caminho do RAPTOR permanece
  rep <- vapply(strsplit(out$routes, "|", fixed = TRUE), function(v) length(v) > 1L && any(v[-1L] == v[-length(v)]), logical(1))
  descartes_mesma_linha <<- descartes_mesma_linha + sum(rep)
  out[!rep]
}
route_cache <- new.env(hash = TRUE, parent = emptyenv())
destinos_candidatos <- list(ida = unique(c(camp$id, post[d %in% camp$id, ret])), volta = unique(c(orig$id, post[d %in% orig$id, ret])))
route_after_bike <- function(from, to, seconds, sense) {
  key <- paste(sense, seconds, sep = "_"); bucket <- route_cache[[key]]
  if (is.null(bucket)) bucket <- list(ids = character(), dados = NULL)
  pendentes <- setdiff(unique(from), bucket$ids)
  if (length(pendentes)) {
    novo <- route(pendentes, destinos_candidatos[[sense]], seconds)
    bucket$dados <- rbindlist(list(bucket$dados, novo), use.names = TRUE); setkey(bucket$dados, from_id, to_id)
    bucket$ids <- c(bucket$ids, pendentes); route_cache[[key]] <- bucket
  }
  bucket$dados[.(unique(from)), nomatch = 0L][to_id %in% to]
}
prune_cache <- function(time, sense) {
  keys <- ls(route_cache, all.names = TRUE); if (!length(keys)) return(invisible(NULL))
  old <- keys[!startsWith(keys, paste0(sense, "_")) | (sense == "ida" & as.integer(sub("^[^_]+_", "", keys)) > time + 1650L)]
  if (length(old)) rm(list = old, envir = route_cache)
}
make <- function(m, tail, pattern_label) {
  m[, pattern := pattern_label]
  m[, porta_s := interno_inicio_s + prefix_s + total_s + (if (tail) op_s + tail_base else 0L) + interno_fim_s]
  m[, caminhada_s := interno_inicio_s + pre_walk + access_s + transfer_s + egress_s + (if (tail) tail_walk else 0L) + interno_fim_s]
  m[, chegada_s := partida_s + porta_s]
  if (!tail) m[, c("ret2", "dev2", "tail_bike", "tail_walk") := list(NA_character_, NA_character_, 0L, 0L)]
  m[porta_s <= 12600L, .(job, perfil, pattern, porta_s, chegada_s, caminhada_s, rides, routes, ret1, dev1, ret2, dev2, pre_bike, tail_bike,
     prefix_s, pre_walk, tail_walk, access_s, wait_s, ride_s, transfer_s, egress_s, first_board, first_board_s, first_alight,
     first_alight_s, last_board, last_board_s, last_alight, last_alight_s, ride_secs, boards, alights)]
}
# conjunto de Pareto (tempo porta a porta × embarques), até +10 min ou +20% sobre o mais rápido (o menor dos dois)
pareto <- function(x) {
  if (is.null(x) || !nrow(x)) return(x)
  x <- copy(x); setorder(x, job, perfil, porta_s, rides, caminhada_s)
  x[, melhor := porta_s[1L], by = .(job, perfil)]
  x[, min_rides_antes := shift(cummin(rides), fill = 99L), by = .(job, perfil)]
  x <- x[rides < min_rides_antes & porta_s <= melhor + pmin(600L, as.integer(0.2 * melhor))]
  x[, c("melhor", "min_rides_antes") := NULL][]
}
TETO_CAMINHADA_C1 <- 1800L
pick <- function(x) { if (!nrow(x)) return(x); setorder(x, job, perfil, porta_s, rides, caminhada_s, pattern, ret1, ret2, first_board, last_alight); x[, .SD[1], by = .(job, perfil)] }
label_suffix <- function(x, suf) { x <- copy(x); cols <- setdiff(names(x), c("job", "perfil")); setnames(x, cols, paste0(cols, suf)); x }
screen <- function(cand, c1, metadata) {
  bike <- merge(cand, label_suffix(c1, "_c1"), by = c("job", "perfil"), all.x = TRUE)
  bike <- merge(bike, metadata, by = c("job", "perfil"))
  bike[, ganho := porta_s_c1 - porta_s]
  bike[, prazo_c1 := sentido == "ida" & !is.na(chegada_s_c1) & chegada_s_c1 <= 28800L]
  bike[, prazo_c2 := sentido == "ida" & chegada_s <= 28800L]
  bike[, mesmo_egresso := pattern == "01" & !is.na(routes_c1) & routes == routes_c1 & last_board == last_board_c1 &
         last_board_s == last_board_s_c1 & last_alight_s < last_alight_s_c1 & grepl("^METRO_|^TREM_", sub(".*[|]", "", routes))]
  bike[, mesmo_acesso := pattern == "10" & !is.na(routes_c1) & routes == routes_c1 & first_alight == first_alight_c1 &
         first_alight_s == first_alight_s_c1 & first_board_s > first_board_s_c1 & last_alight == last_alight_c1 &
         last_alight_s == last_alight_s_c1 & grepl("^METRO_|^TREM_", routes)]
  bike[, status_candidato := fcase(
    is.na(ganho), "EXPANDE_VIABILIDADE",
    (mesmo_egresso | mesmo_acesso) & ganho <= 60 & rides >= rides_c1 & !(prazo_c2 & !prazo_c1), "NAO_APLICAR_MESMO_SERVICO",
    prazo_c1 & !prazo_c2, "ATRASO",
    prazo_c2 & !prazo_c1, "GANHO_PONTUALIDADE",
    ganho > 60, "GANHO_TEMPO",
    ganho < -60, "MAIS_LENTA",
    abs(ganho) <= 60 & (rides < rides_c1 | caminhada_s < caminhada_s_c1), "ALTERNATIVA",
    default = "NAO_APLICAR_ETAPAS")]
  accepted <- c("EXPANDE_VIABILIDADE", "GANHO_PONTUALIDADE", "GANHO_TEMPO", "ALTERNATIVA")
  fields <- c(names(cand), "status_candidato")
  list(raw = pick(bike[, ..fields]), eligible = pick(bike[status_candidato %in% accepted, ..fields]),
       par = pareto(bike[, ..fields]),
       counts = bike[, .(candidatos = .N, elegiveis = sum(status_candidato %in% accepted)), by = .(job, perfil)])
}

times <- sort(unique(cases$partida_urbana_s), decreasing = TRUE)
if (test) times <- c(60000L, 60060L)
for (time in times) {
  tag <- paste0(sprintf("%05d", time), "_", paste(profiles$perfil, collapse = "-"))
  target <- file.path(batches, sprintf("resultado_%s.csv", tag))
  if (file.exists(target) && !test) next
  started <- Sys.time()
  base <- copy(cases[partida_urbana_s == time]); if (!nrow(base)) next
  sense <- unique(base$sentido); stopifnot(length(sense) == 1L)
  prune_cache(time, sense)
  if (test) base <- base[origem_res %in% head(unique(base$origem_res), 6L)]
  base <- merge(base[, k := 1L], copy(profiles)[, k := 1L], by = "k", allow.cartesian = TRUE)[, k := NULL]
  post0 <- post[J(unique(base[job %in% c2jobs, d])), nomatch = 0][, .(d, ret2 = ret, dev2 = dev, tail_base = base_s, tail_bike = bike_s, tail_walk = pe)]
  todo <- merge(base[job %in% c2jobs], pre, by = "o", allow.cartesian = TRUE)
  todo <- todo[, .(job, perfil, op_s, partida_s, interno_inicio_s, interno_fim_s, o, d, from_id = dev, ret1 = ret, dev1 = dev,
                   prefix_s = base_s + op_s, pre_walk = pe, pre_bike = bike_s)]
  baseq <- base[, .(job, perfil, op_s, partida_s, interno_inicio_s, interno_fim_s, o, d, from_id = o, ret1 = NA_character_, dev1 = NA_character_, prefix_s = 0L, pre_walk = 0L, pre_bike = 0L)]
  metadata <- base[, .(job, perfil, sentido)]
  tp0 <- route(baseq$from_id, unique(c(baseq$d, post0$ret2)), time)
  c1all <- make(merge(baseq, tp0, by.x = c("from_id", "d"), by.y = c("from_id", "to_id"), allow.cartesian = TRUE), FALSE, "00")
  c1all <- merge(c1all, baseq[, .(job, perfil, int_s = interno_inicio_s + interno_fim_s)], by = c("job", "perfil"))
  c1sem <- pick(copy(c1all))  # sem o teto de caminhada total, só para auditoria
  c1all <- c1all[caminhada_s - int_s <= TETO_CAMINHADA_C1][, int_s := NULL]
  c1 <- pick(copy(c1all))
  par_c1 <- pareto(c1all); par_c2 <- NULL
  raw <- NULL; eligible <- NULL; n_candidates <- NULL
  for (offset in sort(unique(c(0L, todo$prefix_s)))) {
    ask <- if (offset == 0L) baseq[job %in% c2jobs] else todo[prefix_s == offset]
    if (!nrow(ask)) next
    tails <- post0[d %in% ask$d]
    tp <- if (offset == 0L) tp0 else route_after_bike(ask$from_id, unique(c(ask$d, tails$ret2)), time + offset, sense)
    if (!nrow(tp)) next
    ids <- unique(ask$job); setkey(ask, job)
    for (k in seq(1, length(ids), by = 200L)) {
      sub <- ask[J(ids[k:min(k + 199L, length(ids))]), nomatch = 0]
      via <- merge(merge(sub, tails, by = "d", allow.cartesian = TRUE), tp[egress_s <= 600],
                   by.x = c("from_id", "ret2"), by.y = c("from_id", "to_id"), allow.cartesian = TRUE)
      combos <- make(via, TRUE, if (offset == 0L) "01" else "11")
      if (offset != 0L) {
        direct <- merge(sub, tp, by.x = c("from_id", "d"), by.y = c("from_id", "to_id"), allow.cartesian = TRUE)
        combos <- unique(rbindlist(list(combos, make(direct, FALSE, "10")), use.names = TRUE))
      }
      if (!nrow(combos)) next
      ans <- screen(combos, c1, metadata)
      raw <- pick(rbindlist(list(raw, ans$raw), use.names = TRUE))
      eligible <- pick(rbindlist(list(eligible, ans$eligible), use.names = TRUE))
      par_c2 <- pareto(rbindlist(list(par_c2, ans$par), use.names = TRUE))
      n_candidates <- rbindlist(list(n_candidates, ans$counts), use.names = TRUE)
    }
  }
  if (is.null(raw)) raw <- copy(c1[0])[, status_candidato := character()]
  if (is.null(eligible)) eligible <- raw[0]
  n_candidates <- if (is.null(n_candidates)) base[0, .(job, perfil, candidatos = integer(), elegiveis = integer())] else
    n_candidates[, .(candidatos = sum(candidatos), elegiveis = sum(elegiveis)), by = .(job, perfil)]
  final <- base[, .(job, origem_res, campus, sentido, cenario, rotear_c2, deslocamento_min, ref_s, tipo_referencia, partida_s,
                    partida_urbana_s, interno_inicio_s, interno_fim_s, perfil, op_s)]
  for (n in c("c1", "c2_bruto", "c2_elegivel")) {
    result <- switch(n, c1 = c1, c2_bruto = raw, c2_elegivel = eligible)
    final <- merge(final, label_suffix(result, paste0("_", n)), by = c("job", "perfil"), all.x = TRUE)
  }
  final <- merge(final, c1sem[, .(job, perfil, porta_s_c1_sem_teto = porta_s, caminhada_s_c1_sem_teto = caminhada_s)], by = c("job", "perfil"), all.x = TRUE)
  final <- merge(final, n_candidates, by = c("job", "perfil"), all.x = TRUE)
  final[is.na(candidatos), c("candidatos", "elegiveis") := list(0L, 0L)]
  final[, status := fcoalesce(status_candidato_c2_elegivel, status_candidato_c2_bruto,
          fifelse(is.na(porta_s_c1), "SEM_ROTA_RETORNADA", fifelse(rotear_c2 == 1L, "SEM_C2_RETORNADO", "C2_NAO_VIAVEL")))]
  final[, partida := clock(partida_s)]
  final[, pontual_c1 := ifelse(sentido == "ida", chegada_s_c1 <= 28800L, NA)]
  final[, pontual_c2_bruto := ifelse(sentido == "ida", chegada_s_c2_bruto <= 28800L, NA)]
  final[, pontual_c2_elegivel := ifelse(sentido == "ida", chegada_s_c2_elegivel <= 28800L, NA)]
  final[, delta_bruto_s := porta_s_c1 - porta_s_c2_bruto]
  final[, delta_elegivel_s := porta_s_c1 - porta_s_c2_elegivel]
  stopifnot(nrow(final) == nrow(base), !anyDuplicated(final[, .(job, perfil)]))
  if (test) { fwrite(final, file.path(root, sprintf("verificacao_teste_%05d.csv", time))); message("TESTE ", clock(time), " linhas=", nrow(final)); next }
  tmp <- tempfile(pattern = paste0(basename(target), "."), tmpdir = batches, fileext = ".tmp")
  fwrite(final, tmp)
  if (file.exists(target)) file.remove(tmp) else stopifnot(file.rename(tmp, target))
  chave <- base[, .(job, perfil, origem_res, campus, sentido, cenario, deslocamento_min, partida_s)]
  par <- rbindlist(list(if (!is.null(par_c1) && nrow(par_c1)) copy(par_c1)[, alt := "C1"],
                        if (!is.null(par_c2) && nrow(par_c2)) copy(par_c2)[, alt := "C2"]), use.names = TRUE, fill = TRUE)
  if (nrow(par)) fwrite(merge(chave, par, by = c("job", "perfil")), file.path(batches, sprintf("pareto_%s.csv", tag)))
  message("LOTE ", clock(time), " comparacoes=", nrow(final), " tempo_s=", round(as.numeric(Sys.time() - started, units = "secs"), 1))
}
stop_r5(net)
message("DESCARTES_REEMBARQUE_MESMA_LINHA ", descartes_mesma_linha)
message("SIMULACAO OK")
