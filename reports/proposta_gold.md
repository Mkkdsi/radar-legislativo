# Proposta: camada gold (modelo estrela) — para aprovação do squad

**Status:** proposta, nada foi criado ainda. **Destino:** schema `gold` no Supabase, montado a
partir das tabelas do schema `silver`.

## A ideia em uma frase

Separar **o que aconteceu** (os *fatos*: cada votação e cada voto) de **quem, o quê e quando**
(as *dimensões*: deputado, partido, proposição e data), para que qualquer pergunta vire
"pegue os fatos e filtre/agrupe pelas dimensões".

Chama-se **estrela** porque, no desenho, as tabelas de fato ficam no centro e as dimensões
ficam em volta, como as pontas de uma estrela.

## Diagrama

```
                           ┌────────────────────┐
                           │      dim_data      │
                           │ PK sk_data         │
                           └──┬──────────────┬──┘
                              │              │
┌────────────────────┐   ┌────┴──────────────┴──┐   ┌────────────────────┐
│    dim_deputado    │   │      fato_voto       │   │    dim_partido     │
│ PK sk_deputado     ├───┤ PK id_votacao +      ├───┤ PK sk_partido      │
└────────────────────┘   │    sk_deputado       │   └────────────────────┘
                         │ FK sk_deputado       │     (partido NO MOMENTO
                         │ FK sk_partido        │      do voto)
                         │ FK sk_data           │
                         │ FK sk_proposicao ────┼──┐
                         └──────────┬───────────┘  │
                                    │ id_votacao   │
                         ┌──────────┴───────────┐  │  ┌────────────────────┐
                         │     fato_votacao     │  └──┤   dim_proposicao   │
                         │ PK id_votacao        ├─────┤ PK sk_proposicao   │
                         │ FK sk_data           │     └────────────────────┘
                         │ FK sk_proposicao     │
                         └──────────────────────┘
PK = chave primária (identifica a linha)   FK = chave estrangeira (aponta para uma dimensão)
```

## Tabelas

### Fatos (o que aconteceu)

**`fato_votacao`**: 1 linha = 1 votação (≈ 4.280 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| `id_votacao` **PK** | texto | id da votação na API (ex.: `2645346-18`) |
| `sk_data` FK | inteiro | dia da votação → `dim_data` |
| `sk_proposicao` FK | inteiro | proposição votada → `dim_proposicao` (`-1` = sem proposição) |
| `sigla_orgao` | texto | onde foi votada (PLEN = plenário, CCJC, ...) |
| `descricao` | texto | texto do resultado |
| `aprovada` | booleano | resultado (nulo quando a API não informa) |
| `nominal` | booleano | tem voto individual por deputado? |
| `votos_indisponiveis` | booleano | a API respondeu 404 (decisão D) |
| `qtd_votos`, `qtd_sim`, `qtd_nao`, `qtd_abstencao`, `qtd_obstrucao`, `qtd_artigo_17`, `qtd_voto_indisponivel` | inteiro | **medidas**: totais já somados a partir dos votos |

**`fato_voto`**: 1 linha = 1 deputado em 1 votação (≈ 16.180 linhas)

| Coluna | Tipo | O que é |
|---|---|---|
| `id_votacao` + `sk_deputado` **PK** | | um deputado vota uma vez por votação |
| `id_votacao` | texto | liga com `fato_votacao` |
| `sk_deputado` FK | inteiro | → `dim_deputado` |
| `sk_partido` FK | inteiro | partido **no momento do voto** → `dim_partido` (decisão A) |
| `sk_data` FK | inteiro | → `dim_data` |
| `sk_proposicao` FK | inteiro | → `dim_proposicao` (repetido aqui para não precisar juntar os dois fatos) |
| `tipo_voto` | texto | sim, nao, abstencao, obstrucao, artigo_17 (nulo se indisponível) |
| `voto_sim`, `voto_nao`, `voto_abstencao`, `voto_obstrucao`, `voto_artigo_17` | inteiro 0/1 | **medidas**: somar = contar votos |
| `tipo_voto_indisponivel` | booleano | a API não informou o voto (466 votos de 1 votação) |

### Dimensões (quem, o quê, quando)

**`dim_data`**: 1 linha = 1 dia (calendário completo, do ano da proposição mais antiga até 31/12/2026)

`sk_data` **PK** (inteiro AAAAMMDD, ex.: 20260902) · `data` · `ano` · `semestre` · `trimestre` ·
`mes` · `nome_mes` · `ano_mes` (`2026-09`) · `semana_ano` · `dia_semana` · `nome_dia_semana` ·
`fim_de_semana`

**`dim_deputado`**: 1 linha = 1 deputado (648)

`sk_deputado` **PK** · `id_deputado` (id da API) · `nome` · `sigla_uf` · `sigla_partido_atual` ·
`sem_partido` · `id_legislatura` · `url_foto`

**`dim_partido`**: 1 linha = 1 partido

`sk_partido` **PK** · `id_partido` (id da API; nulo para partidos extintos) · `sigla` · `nome` ·
`ativo` (está na lista atual de partidos da API?)
Inclui os 21 partidos atuais, os extintos que aparecem no histórico (PSC, PROS, PTB, PATRIOTA),
e duas linhas especiais: `0 = Sem partido` e `-1 = Não informado`.

**`dim_proposicao`**: 1 linha = 1 proposição (4.322 + 1 especial)

`sk_proposicao` **PK** · `id_proposicao` (id da API) · `sigla_tipo` · `numero` · `ano` ·
`identificacao` (`PL 5725/2026`) · `ementa` · `data_apresentacao` · `origem`
Linha especial `-1 = Sem proposição`, para as votações que não citam proposição (≈ 3.040).

## Termos usados, em linguagem simples

- **Granularidade (o "1 linha = ...")**: o nível de detalhe de cada fato. Por isso há dois
  fatos: um no nível da votação, outro no nível do voto individual.
- **Medida**: número que faz sentido somar (`qtd_sim`, `voto_sim`).
- **Chave substituta (`sk_...`)**: número próprio do modelo, em vez do id da API. Serve para
  ter as linhas especiais (`-1 = Sem proposição`), para incluir partidos extintos que não têm
  id e para não depender de como a API numera as coisas. O id da API continua guardado.
- **Linha "-1"**: assim o fato nunca fica com a chave vazia, e o "sem proposição" aparece
  como um grupo nos relatórios, em vez de sumir.

## 3 perguntas que o modelo responde

**1. Como cada partido votou nas proposições de um período?** (ex.: outubro/2026)

```sql
SELECT p.sigla, pr.identificacao,
       SUM(f.voto_sim) AS sim, SUM(f.voto_nao) AS nao
FROM gold.fato_voto f
JOIN gold.dim_partido    p  USING (sk_partido)
JOIN gold.dim_proposicao pr USING (sk_proposicao)
JOIN gold.dim_data       d  USING (sk_data)
WHERE d.ano_mes = '2026-10' AND NOT f.tipo_voto_indisponivel
GROUP BY p.sigla, pr.identificacao;
```

**2. Quais deputados mais votaram diferente da maioria do próprio partido?** (coesão
partidária): `fato_voto` × `dim_deputado` × `dim_partido`, comparando o voto de cada deputado
com o voto mais comum do partido dele naquela votação.

**3. Quantas votações foram aprovadas por mês e por tipo de proposição?** (PL, PEC, REQ...):
`fato_votacao` × `dim_data` × `dim_proposicao`, somando `aprovada`.

## Limitações que o squad precisa saber

- **Só 52 votações nominais em 180 dias** (2026 é ano eleitoral). As perguntas sobre votos
  individuais têm uma base pequena.
- **Não votar não é o mesmo que faltar.** A API lista só quem votou, então o modelo não permite
  calcular faltas (para isso seria preciso extrair a lista de presença).
- **O partido de `dim_deputado` é o atual.** Para analisar votos, use `sk_partido` do
  `fato_voto`, que é o partido na data do voto.
- **466 votos de 1 votação vêm sem tipo:** filtre com `tipo_voto_indisponivel`.
- O histórico de filiação (`silver.deputados_partidos_historico`) fica fora do modelo, porque a
  API não informa as datas de cada filiação.

## Decisões para o squad aprovar

1. Usar **chaves substitutas** (`sk_...`) com linhas especiais `-1`/`0`, ou os ids da API direto?
2. Repetir `sk_proposicao` e `sk_data` no `fato_voto`, para as consultas não precisarem juntar
   os dois fatos?
3. Criar agora uma `dim_orgao` (plenário e comissões), ou deixar só a `sigla_orgao` no fato
   por enquanto?
4. Carga da gold igual à da silver (**substituir tudo** a cada execução), já que o volume é
   pequeno?
