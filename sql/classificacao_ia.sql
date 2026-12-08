-- Tabelas da Camada de IA (classificação temática das proposições).
-- {silver} e {controle} são trocados pelos nomes dos schemas (ou os de ensaio, *_teste).
-- Pode rodar quantas vezes quiser: só cria o que ainda não existe.

CREATE SCHEMA IF NOT EXISTS {silver};
CREATE SCHEMA IF NOT EXISTS {controle};

-- Uma linha por execução da classificação: quanto foi feito e quanto custou.
CREATE TABLE IF NOT EXISTS {controle}.execucoes_ia (
    id_execucao_ia           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    -- execução da rotina diária que chamou a classificação (nulo = rodada à mão)
    id_execucao              bigint REFERENCES {controle}.execucoes (id_execucao),
    iniciada_em              timestamptz NOT NULL DEFAULT now(),
    terminada_em             timestamptz,
    -- parcial = algumas proposições ficaram sem classificação (tentadas de novo depois);
    -- limite_diario = a cota do dia do free tier acabou (continua no dia seguinte)
    status                   text NOT NULL DEFAULT 'em_andamento'
                             CHECK (status IN ('em_andamento', 'sucesso', 'parcial',
                                               'limite_diario', 'falha')),
    modelo                   text NOT NULL,
    versao_prompt            text NOT NULL,
    chamadas                 integer NOT NULL DEFAULT 0,
    proposicoes_classificadas integer NOT NULL DEFAULT 0,
    proposicoes_com_erro     integer NOT NULL DEFAULT 0,
    tokens_entrada           bigint  NOT NULL DEFAULT 0,
    tokens_saida             bigint  NOT NULL DEFAULT 0,
    -- quanto custaria no plano PAGO (no free tier o custo real é zero)
    custo_usd                numeric(12, 6) NOT NULL DEFAULT 0,
    mensagem                 text
);

-- O resultado: uma linha por proposição + versão do prompt + modelo.
-- Mudou o prompt (v2) ou o modelo? Entra uma linha nova ao lado da antiga.
CREATE TABLE IF NOT EXISTS {silver}.proposicoes_classificacao_ia (
    id_proposicao      bigint  NOT NULL,
    versao_prompt      text    NOT NULL,
    modelo             text    NOT NULL,
    tema_principal     text    NOT NULL,
    temas_secundarios  text[]  NOT NULL,
    resumo             text    NOT NULL,
    confianca          text    NOT NULL CHECK (confianca IN ('alta', 'media', 'baixa')),
    -- "impressão digital" da ementa classificada: se a Câmara corrigir o texto, reclassifica
    hash_ementa        text    NOT NULL,
    -- tokens e custo da chamada divididos igualmente entre as proposições dela
    tokens_entrada     integer NOT NULL,
    tokens_saida       integer NOT NULL,
    custo_usd          numeric(12, 8) NOT NULL,
    classificado_em    timestamptz NOT NULL DEFAULT now(),
    id_execucao_ia     bigint REFERENCES {controle}.execucoes_ia (id_execucao_ia),
    PRIMARY KEY (id_proposicao, versao_prompt, modelo)
);

-- Origem do tema: 'ia' (classificado pelo Gemini) ou 'heranca' (requerimento que cita um
-- projeto da base e copia o tema dele, sem chamar a IA). As linhas antigas ficam como 'ia'.
ALTER TABLE {silver}.proposicoes_classificacao_ia
    ADD COLUMN IF NOT EXISTS origem_tema text NOT NULL DEFAULT 'ia'
        CHECK (origem_tema IN ('ia', 'heranca')),
    ADD COLUMN IF NOT EXISTS id_proposicao_origem bigint;

-- Temas que a própria Câmara atribui (/proposicoes/{{id}}/temas), para medir a concordância.
CREATE TABLE IF NOT EXISTS {silver}.proposicoes_temas_oficiais (
    id_proposicao  bigint  NOT NULL,
    cod_tema       integer NOT NULL,
    tema           text    NOT NULL,
    relevancia     integer,
    PRIMARY KEY (id_proposicao, cod_tema)
);

-- Quais proposições já tiveram os temas oficiais buscados (inclusive as que não têm
-- nenhum tema: sem esta tabela, elas seriam buscadas de novo toda vez).
CREATE TABLE IF NOT EXISTS {controle}.temas_oficiais_buscados (
    id_proposicao  bigint PRIMARY KEY,
    qtd_temas      integer NOT NULL,
    buscado_em     timestamptz NOT NULL DEFAULT now()
);
