-- CAMADA GOLD: modelo estrela montado a partir da silver (proposta em reports/proposta_gold.md).
--
-- Trocas feitas pelo Python (src/gold.py) antes de rodar:
--   {silver}         schema de origem (silver, ou silver_teste)
--   {gold}           schema de destino (gold, ou gold_teste)
--   {fonte_ia}       subconsulta com o tema da IA de cada proposição (ou vazia, se não houver)
--   {valores_temas}  lista (codigo, nome) dos temas, tirada de src/temas.py
--
-- Recarga "tudo ou nada": o Python roda este arquivo inteiro numa única transação.
-- Se qualquer comando ou conferência falhar, nada muda e a gold anterior continua valendo.
--
-- Chaves substitutas (sk_...): numeradas a cada recarga. Para guardar uma referência
-- fora do banco, use o id da API (id_deputado, id_proposicao...), que não muda.
--
-- Atenção: este arquivo é dividido no ponto e vírgula. Não use esse caractere em textos.

CREATE SCHEMA IF NOT EXISTS {gold};

DROP TABLE IF EXISTS {gold}.fato_voto, {gold}.fato_votacao, {gold}.dim_proposicao,
    {gold}.dim_deputado, {gold}.dim_partido, {gold}.dim_data CASCADE;

-- =============================================================================
-- dim_data: 1 linha = 1 dia, de 1º de janeiro do ano do dado mais antigo
-- até 31/12 do ano que vem (a rotina continua rodando no ano seguinte).
-- =============================================================================
CREATE TABLE {gold}.dim_data AS
WITH limites AS (
    SELECT COALESCE(LEAST((SELECT min(data_apresentacao)::date FROM {silver}.proposicoes),
                          (SELECT min(data)::date FROM {silver}.votacoes)),
                    current_date) AS mais_antiga
), dias AS (
    SELECT generate_series(make_date(extract(year FROM mais_antiga)::int, 1, 1),
                           make_date(extract(year FROM current_date)::int + 1, 12, 31),
                           interval '1 day')::date AS data
    FROM limites
)
SELECT to_char(data, 'YYYYMMDD')::int                          AS sk_data,
       data,
       extract(year FROM data)::int                            AS ano,
       CASE WHEN extract(month FROM data) <= 6 THEN 1 ELSE 2 END AS semestre,
       extract(quarter FROM data)::int                         AS trimestre,
       extract(month FROM data)::int                           AS mes,
       (ARRAY['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho',
              'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'])
           [extract(month FROM data)::int]                     AS nome_mes,
       to_char(data, 'YYYY-MM')                                AS ano_mes,
       extract(week FROM data)::int                            AS semana_ano,
       extract(isodow FROM data)::int                          AS dia_semana,
       (ARRAY['segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira',
              'sexta-feira', 'sábado', 'domingo'])
           [extract(isodow FROM data)::int]                    AS nome_dia_semana,
       extract(isodow FROM data) >= 6                          AS fim_de_semana
FROM dias;

-- =============================================================================
-- dim_partido: partidos da lista atual da API (ativo = true) + siglas que só
-- aparecem nos votos, no histórico ou nos deputados (extintos, como PSC, e o DC)
-- + duas linhas especiais: 0 = Sem partido e -1 = Não informado.
-- =============================================================================
CREATE TABLE {gold}.dim_partido AS
WITH outras_siglas AS (
    SELECT deputado_sigla_partido AS sigla, deputado_id_partido AS id_partido FROM {silver}.votos
    UNION ALL
    SELECT sigla_partido, NULL::bigint FROM {silver}.deputados_partidos_historico
    UNION ALL
    SELECT sigla_partido_atual, id_partido_atual FROM {silver}.deputados
), fora_da_lista AS (
    SELECT sigla, max(id_partido) AS id_partido
    FROM outras_siglas
    WHERE sigla IS NOT NULL AND sigla NOT IN (SELECT sigla FROM {silver}.partidos)
    GROUP BY sigla
), todos AS (
    SELECT id AS id_partido, sigla, nome, true AS ativo FROM {silver}.partidos
    UNION ALL
    SELECT id_partido, sigla, sigla, false FROM fora_da_lista
)
SELECT row_number() OVER (ORDER BY sigla)::int AS sk_partido, id_partido, sigla, nome, ativo
FROM todos
UNION ALL SELECT 0, NULL, 'S/PART', 'Sem partido', false
UNION ALL SELECT -1, NULL, 'N/I', 'Não informado', false;

-- =============================================================================
-- dim_deputado: deputados da silver + quem só aparece nos votos (com os dados
-- do voto mais recente), para nenhum voto ficar sem deputado.
-- =============================================================================
CREATE TABLE {gold}.dim_deputado AS
WITH so_nos_votos AS (
    SELECT DISTINCT ON (v.deputado_id)
           v.deputado_id, v.deputado_nome, v.deputado_sigla_uf, v.deputado_sigla_partido,
           v.deputado_sem_partido, v.deputado_id_legislatura, v.deputado_url_foto
    FROM {silver}.votos v
    JOIN {silver}.votacoes t ON t.id = v.id_votacao
    WHERE NOT EXISTS (SELECT 1 FROM {silver}.deputados d WHERE d.id = v.deputado_id)
    ORDER BY v.deputado_id, t.data DESC
), todos AS (
    SELECT id AS id_deputado, nome, sigla_uf, sigla_partido_atual, sem_partido,
           id_legislatura, url_foto, true AS na_lista_deputados
    FROM {silver}.deputados
    UNION ALL
    SELECT deputado_id, deputado_nome, deputado_sigla_uf, deputado_sigla_partido,
           deputado_sem_partido, deputado_id_legislatura, deputado_url_foto, false
    FROM so_nos_votos
)
SELECT row_number() OVER (ORDER BY id_deputado)::int AS sk_deputado, *
FROM todos;

-- =============================================================================
-- dim_proposicao: proposições da silver + tema da Camada de IA
-- + linha especial -1 = Sem proposição (votações que não citam proposição).
-- origem_tema_ia: 'ia' (Gemini) ou 'heranca' (REQ que copia o tema do projeto citado).
-- Tipos fora da IA (PDL, TVR...) e as ainda não classificadas ficam "nao_classificado".
-- =============================================================================
CREATE TABLE {gold}.dim_proposicao AS
WITH temas (codigo, nome) AS (VALUES {valores_temas}),
ia AS {fonte_ia}
SELECT row_number() OVER (ORDER BY p.id)::int               AS sk_proposicao,
       p.id                                                 AS id_proposicao,
       p.sigla_tipo,
       p.numero::int                                        AS numero,
       p.ano::int                                           AS ano,
       p.sigla_tipo || ' ' || p.numero || '/' || p.ano      AS identificacao,
       p.ementa,
       p.data_apresentacao::date                            AS data_apresentacao,
       p.origem,
       COALESCE(ia.tema_principal, 'nao_classificado')      AS tema_ia,
       COALESCE(t.nome, 'Não classificado')                 AS tema_ia_nome,
       ia.resumo                                            AS resumo_ia,
       ia.confianca                                         AS confianca_ia,
       ia.origem_tema                                       AS origem_tema_ia
FROM {silver}.proposicoes p
LEFT JOIN ia ON ia.id_proposicao = p.id
LEFT JOIN temas t ON t.codigo = ia.tema_principal
UNION ALL
SELECT -1, NULL, NULL, NULL, NULL, 'Sem proposição', NULL, NULL, NULL,
       'sem_proposicao', 'Sem proposição', NULL, NULL, NULL;

-- =============================================================================
-- fato_votacao: 1 linha = 1 votação, com os totais de votos já somados.
--
-- Ligação com a proposição: a API só preenche id_proposicao em parte das votações,
-- mas o próprio id da votação já diz em qual proposição ela aconteceu
-- ("2655570-39" = votação nº 39 da proposição 2655570). Conferido: sempre que a API
-- preenche id_proposicao, ele é igual ao número antes do traço. Então usamos o campo
-- da API e, se ele vier vazio, o número do id. Se a proposição não estiver na base
-- (ex.: apresentada antes da janela de extração), a votação fica em -1.
-- ligacao_proposicao conta de onde veio: api, id_votacao ou sem_proposicao_na_base.
-- =============================================================================
CREATE TABLE {gold}.fato_votacao AS
WITH totais AS (
    SELECT id_votacao,
           count(*)                                                   AS qtd_votos,
           count(*) FILTER (WHERE tipo_voto_padronizado = 'sim')       AS qtd_sim,
           count(*) FILTER (WHERE tipo_voto_padronizado = 'nao')       AS qtd_nao,
           count(*) FILTER (WHERE tipo_voto_padronizado = 'abstencao') AS qtd_abstencao,
           count(*) FILTER (WHERE tipo_voto_padronizado = 'obstrucao') AS qtd_obstrucao,
           count(*) FILTER (WHERE tipo_voto_padronizado = 'artigo_17') AS qtd_artigo_17,
           count(*) FILTER (WHERE tipo_voto_indisponivel)             AS qtd_voto_indisponivel
    FROM {silver}.votos
    GROUP BY id_votacao
)
SELECT t.id                                   AS id_votacao,
       to_char(t.data, 'YYYYMMDD')::int       AS sk_data,
       COALESCE(p.sk_proposicao, -1)          AS sk_proposicao,
       t.sigla_orgao,
       t.descricao,
       t.aprovacao                            AS aprovada,
       t.nominal,
       t.votos_indisponiveis,
       CASE WHEN p.sk_proposicao IS NULL THEN 'sem_proposicao_na_base'
            WHEN t.id_proposicao IS NOT NULL THEN 'api'
            ELSE 'id_votacao' END                AS ligacao_proposicao,
       COALESCE(x.qtd_votos, 0)::int             AS qtd_votos,
       COALESCE(x.qtd_sim, 0)::int               AS qtd_sim,
       COALESCE(x.qtd_nao, 0)::int               AS qtd_nao,
       COALESCE(x.qtd_abstencao, 0)::int         AS qtd_abstencao,
       COALESCE(x.qtd_obstrucao, 0)::int         AS qtd_obstrucao,
       COALESCE(x.qtd_artigo_17, 0)::int         AS qtd_artigo_17,
       COALESCE(x.qtd_voto_indisponivel, 0)::int AS qtd_voto_indisponivel
FROM (SELECT *,
             CASE WHEN id ~ '^[0-9]+-[0-9]+$' THEN split_part(id, '-', 1)::bigint END
                 AS id_proposicao_do_id
      FROM {silver}.votacoes) t
LEFT JOIN {gold}.dim_proposicao p
       ON p.id_proposicao = COALESCE(t.id_proposicao, t.id_proposicao_do_id)
LEFT JOIN totais x ON x.id_votacao = t.id;

-- =============================================================================
-- fato_voto: 1 linha = 1 deputado em 1 votação. O partido é o do MOMENTO do voto.
-- Colunas voto_* valem 0 ou 1: somar = contar votos.
-- =============================================================================
CREATE TABLE {gold}.fato_voto AS
SELECT v.id_votacao,
       d.sk_deputado,
       CASE WHEN v.deputado_sem_partido THEN 0
            ELSE COALESCE(pa.sk_partido, -1) END                       AS sk_partido,
       f.sk_data,
       f.sk_proposicao,
       v.tipo_voto_padronizado                                          AS tipo_voto,
       (v.tipo_voto_padronizado IS NOT DISTINCT FROM 'sim')::int        AS voto_sim,
       (v.tipo_voto_padronizado IS NOT DISTINCT FROM 'nao')::int        AS voto_nao,
       (v.tipo_voto_padronizado IS NOT DISTINCT FROM 'abstencao')::int  AS voto_abstencao,
       (v.tipo_voto_padronizado IS NOT DISTINCT FROM 'obstrucao')::int  AS voto_obstrucao,
       (v.tipo_voto_padronizado IS NOT DISTINCT FROM 'artigo_17')::int  AS voto_artigo_17,
       COALESCE(v.tipo_voto_indisponivel, false)                        AS tipo_voto_indisponivel
FROM {silver}.votos v
JOIN {gold}.fato_votacao f ON f.id_votacao = v.id_votacao
JOIN {gold}.dim_deputado d ON d.id_deputado = v.deputado_id
LEFT JOIN {gold}.dim_partido pa ON pa.sigla = v.deputado_sigla_partido AND pa.sk_partido > 0;

-- =============================================================================
-- Chaves: o próprio banco recusa linhas repetidas ou fatos apontando para o vazio.
-- =============================================================================
ALTER TABLE {gold}.dim_data       ADD PRIMARY KEY (sk_data);
ALTER TABLE {gold}.dim_partido    ADD PRIMARY KEY (sk_partido);
ALTER TABLE {gold}.dim_deputado   ADD PRIMARY KEY (sk_deputado);
ALTER TABLE {gold}.dim_proposicao ADD PRIMARY KEY (sk_proposicao);
ALTER TABLE {gold}.fato_votacao   ADD PRIMARY KEY (id_votacao);
ALTER TABLE {gold}.fato_voto      ADD PRIMARY KEY (id_votacao, sk_deputado);

ALTER TABLE {gold}.dim_partido    ADD UNIQUE (sigla);
ALTER TABLE {gold}.dim_deputado   ADD UNIQUE (id_deputado);
ALTER TABLE {gold}.dim_proposicao ADD UNIQUE (id_proposicao);

ALTER TABLE {gold}.fato_votacao
    ALTER COLUMN sk_data SET NOT NULL,
    ALTER COLUMN sk_proposicao SET NOT NULL,
    ADD FOREIGN KEY (sk_data) REFERENCES {gold}.dim_data,
    ADD FOREIGN KEY (sk_proposicao) REFERENCES {gold}.dim_proposicao;

ALTER TABLE {gold}.fato_voto
    ALTER COLUMN sk_partido SET NOT NULL,
    ALTER COLUMN sk_data SET NOT NULL,
    ALTER COLUMN sk_proposicao SET NOT NULL,
    ADD FOREIGN KEY (id_votacao) REFERENCES {gold}.fato_votacao,
    ADD FOREIGN KEY (sk_deputado) REFERENCES {gold}.dim_deputado,
    ADD FOREIGN KEY (sk_partido) REFERENCES {gold}.dim_partido,
    ADD FOREIGN KEY (sk_data) REFERENCES {gold}.dim_data,
    ADD FOREIGN KEY (sk_proposicao) REFERENCES {gold}.dim_proposicao;

-- Índices para os filtros mais comuns nos fatos
CREATE INDEX ON {gold}.fato_voto (sk_partido);
CREATE INDEX ON {gold}.fato_voto (sk_proposicao);
CREATE INDEX ON {gold}.fato_votacao (sk_data);

-- =============================================================================
-- Descrições (aparecem no painel do Supabase e em ferramentas de BI)
-- =============================================================================
COMMENT ON TABLE {gold}.fato_votacao IS '1 linha = 1 votação, com totais de votos (medidas qtd_*)';
COMMENT ON TABLE {gold}.fato_voto IS '1 linha = 1 deputado em 1 votação. sk_partido = partido no momento do voto';
COMMENT ON TABLE {gold}.dim_data IS '1 linha = 1 dia (calendário). sk_data = AAAAMMDD';
COMMENT ON TABLE {gold}.dim_deputado IS '1 linha = 1 deputado. O partido aqui é o ATUAL (para votos, use fato_voto.sk_partido)';
COMMENT ON TABLE {gold}.dim_partido IS '1 linha = 1 partido. ativo = está na lista atual da API. 0 = Sem partido, -1 = Não informado';
COMMENT ON TABLE {gold}.dim_proposicao IS '1 linha = 1 proposição, com o tema da Camada de IA. -1 = Sem proposição';
