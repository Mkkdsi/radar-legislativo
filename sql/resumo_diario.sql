-- Resumo da última rotina diária, para o alerta do Telegram (enviado pelo n8n).
--
-- Só LÊ (SELECT). Roda com o usuário somente leitura do n8n (src/usuario_leitura.py).
-- Este texto é copiado, igualzinho, no nó "Resumo no banco" de
-- n8n/workflow_radar_legislativo.json (um teste confere que os dois são iguais).
--
-- Devolve UMA linha:
--   proposicoes_novas / votacoes_novas: quantas linhas a última rotina inseriu
--   temas_top: os 3 temas (da IA) mais frequentes entre as proposições novas
--   status, mensagem_erro, ia_status: para avisar se alguma etapa falhou
--   gold_votacoes x silver_votacoes: se forem diferentes, a gold não foi recriada
WITH ult AS (
  SELECT *
  FROM controle.execucoes
  WHERE tipo = 'incremental'
  ORDER BY iniciada_em DESC
  LIMIT 1
),
ia AS (
  SELECT x.status, x.proposicoes_classificadas
  FROM controle.execucoes_ia x
  JOIN ult USING (id_execucao)
  ORDER BY x.iniciada_em DESC
  LIMIT 1
),
versao_atual AS (
  SELECT versao_prompt, modelo
  FROM controle.execucoes_ia
  ORDER BY iniciada_em DESC
  LIMIT 1
),
novas_com_tema AS (
  SELECT c.tema_principal
  FROM silver.proposicoes p
  JOIN silver.proposicoes_classificacao_ia c ON c.id_proposicao = p.id
  JOIN versao_atual v ON v.versao_prompt = c.versao_prompt AND v.modelo = c.modelo
  CROSS JOIN ult
  -- só o que entrou DURANTE a rotina (cargas feitas à mão depois dela não contam)
  WHERE p.carregado_em >= ult.iniciada_em
    AND p.carregado_em <= COALESCE(ult.terminada_em, now())
),
temas AS (
  SELECT tema_principal, COUNT(*) AS n
  FROM novas_com_tema
  GROUP BY tema_principal
  ORDER BY n DESC, tema_principal
  LIMIT 3
)
SELECT
  ult.id_execucao,
  ult.status,
  to_char(ult.iniciada_em AT TIME ZONE 'America/Sao_Paulo', 'DD/MM/YYYY HH24:MI') AS inicio,
  (ult.iniciada_em AT TIME ZONE 'America/Sao_Paulo')::date
    = (now() AT TIME ZONE 'America/Sao_Paulo')::date AS e_de_hoje,
  to_char(ult.janela_inicio, 'DD/MM') || ' a ' || to_char(ult.janela_fim, 'DD/MM') AS janela,
  COALESCE((ult.linhas_inseridas ->> 'proposicoes')::int, 0) AS proposicoes_novas,
  (SELECT COUNT(*) FROM novas_com_tema) AS proposicoes_novas_com_tema,
  COALESCE((ult.linhas_inseridas ->> 'votacoes')::int, 0) AS votacoes_novas,
  ult.mensagem_erro,
  ia.status AS ia_status,
  COALESCE(ia.proposicoes_classificadas, 0) AS ia_classificadas,
  (SELECT json_agg(json_build_object('tema', tema_principal, 'n', n)) FROM temas) AS temas_top,
  (SELECT COUNT(*) FROM gold.fato_votacao) AS gold_votacoes,
  (SELECT COUNT(*) FROM silver.votacoes) AS silver_votacoes
FROM ult
LEFT JOIN ia ON true
