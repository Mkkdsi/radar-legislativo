-- Tabela de controle das execuções da carga (rotina diária e cargas manuais).
-- {controle} é trocado pelo nome do schema ("controle", ou "controle_teste" no ensaio).
-- Pode rodar quantas vezes quiser: só cria o que ainda não existe.

CREATE SCHEMA IF NOT EXISTS {controle};

CREATE TABLE IF NOT EXISTS {controle}.execucoes (
    id_execucao        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    -- completa (180 dias), incremental (rotina diária) ou carga_inicial (registro da carga feita antes do controle existir)
    tipo               text        NOT NULL,
    -- timestamptz = data e hora COM fuso. O banco guarda em UTC (o GitHub Actions também roda em UTC)
    iniciada_em        timestamptz NOT NULL DEFAULT now(),
    terminada_em       timestamptz,
    status             text        NOT NULL DEFAULT 'em_andamento'
                       CHECK (status IN ('em_andamento', 'sucesso', 'falha')),
    -- período buscado na API (datas da Câmara, sem fuso: decisão F)
    janela_inicio      date        NOT NULL,
    janela_fim         date        NOT NULL,
    -- linhas por tabela, ex.: {{"votos": 120, "votacoes": 15}}
    linhas_inseridas   jsonb,
    linhas_atualizadas jsonb,
    -- mensagem de erro já mascarada (nunca contém a senha)
    mensagem_erro      text,
    observacao         text
);
