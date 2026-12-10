-- Etapa 0 da calibração GPS: descobrir quais tabelas de GPS e de viagens realizadas
-- a SMTR publica hoje no datalake (projeto rj-smtr) e quais colunas elas têm.
-- Rodar no console do BigQuery (console.cloud.google.com/bigquery), no projeto do usuário.
-- Custo: INFORMATION_SCHEMA lê só metadados (poucos MB).
-- Exportar o resultado como CSV para: gps_calibracao/00_tabelas.csv
--
-- Tentativa A (todos os datasets da região). Se der erro de permissão ou de região,
-- trocar `region-us` por `region-southamerica-east1`; se ainda falhar, usar a tentativa B.

SELECT table_schema, table_name, column_name, data_type
FROM `rj-smtr`.`region-us`.INFORMATION_SCHEMA.COLUMNS
WHERE LOWER(table_name) LIKE '%gps%'
   OR LOWER(table_name) LIKE '%viagem%'
ORDER BY table_schema, table_name, ordinal_position;

-- Tentativa B (datasets conhecidos, um por vez; rodar só a que funcionar):
-- SELECT table_name, column_name, data_type FROM `rj-smtr.br_rj_riodejaneiro_veiculos.INFORMATION_SCHEMA.COLUMNS`;
-- SELECT table_name, column_name, data_type FROM `rj-smtr.projeto_subsidio_sppo.INFORMATION_SCHEMA.COLUMNS`;
-- SELECT table_name, column_name, data_type FROM `rj-smtr.monitoramento.INFORMATION_SCHEMA.COLUMNS`;
