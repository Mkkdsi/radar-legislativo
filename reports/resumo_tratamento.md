# Resumo do tratamento — bronze → silver

- **Extração:** 2026-11-27 · período 2026-06-01 a 2026-11-27 (180 dias)
- **Arquivos:** `data/silver/<tabela>_<data>_<N>d.parquet` e `.csv` (separador `;`)

## Antes e depois por tabela

| Tabela silver | Linhas bronze | Linhas silver | Duplicados removidos | Outras remoções / agrupamentos | Nulos bronze | Nulos silver |
|---|---:|---:|---:|---|---:|---:|
| partidos | 21 | 21 | 0 | - | 0 | 0 |
| deputados | 878 | 648 | 2 | 228 linhas de histórico agrupadas (1 por deputado) | 170 | 136 |
| deputados_partidos_historico | 878 | 856 | 0 | 2 cópias idênticas + 20 linhas de mesmo deputado e partido com outra grafia de nome, agrupadas | 170 | 3 |
| proposicoes | 4,322 | 4,322 | 0 | +1,147 vindas por referência de votação | 0 | 0 |
| votacoes | 4,280 | 4,280 | 0 | - | 6,537 | 9,577 |
| votos | 16,180 | 16,180 | 0 | 0 votos sem votação removidos | 734 | 1,200 |

Por que os nulos mudam: textos vazios e `S.PART.` viram nulo de propósito; as colunas novas de ids (`id_evento`, `id_proposicao`...) herdam os nulos das URIs que substituíram; `proposicao_na_base` fica nulo quando a votação não tem proposição; e `tipo_voto_padronizado` repete os nulos de `tipo_voto`. Em deputados, os nulos caem porque as linhas de histórico foram agrupadas.

## Achados que só apareceram no período completo (fora da amostra)

- **466 votos sem `tipo_voto`**, todos da(s) votação(ões) `2645346-18`. A própria API devolve `"tipoVoto": null` (confirmado consultando de novo em 27/11 e 29/11). Tratamento: os votos ficam, com `tipo_voto` nulo e `tipo_voto_indisponivel` = verdadeiro (mesmo padrão da decisão D). **Atenção na análise:** nessa votação não dá para contar sim/não.
- **33 votações com 404** na API: ficam com `votos_indisponiveis` = verdadeiro (decisão D).

## Proposições referenciadas por votações (decisão C)

- Votações do período que apontam para uma proposição: **1,240**
- Proposições referenciadas que não estavam na base: **1,147**
- Recuperadas em `/proposicoes/{id}` e incluídas com `origem = referencia_votacao`: **1,147**
- Continuaram sem correspondência (404 na API): **0**
- Votações sem nenhuma proposição vinculada (sem URI na fonte): **3,040** — nada a buscar
- Resultado: votações com `proposicao_na_base` = verdadeiro: **1,240**; falso: **0**

## Conferência: os problemas sumiram?

Mesmas funções de `src/verificacoes.py` usadas na análise, rodadas na bronze (período completo) e na silver.

| Tabela | Verificação | Bronze | Silver | OK? |
|---|---|---:|---:|:---:|
| partidos | espaços sobrando | 0 | 0 | ✅ |
| partidos | caracteres estranhos | 0 | 0 | ✅ |
| partidos | textos vazios | 0 | 0 | ✅ |
| partidos | linhas duplicadas | 0 | 0 | ✅ |
| partidos | 'S.PART.' usado como sigla | 0 | 0 | ✅ |
| partidos | colunas de data guardadas como texto | 0 | 0 | ✅ |
| partidos | colunas fora do padrão de nome | 0 | 0 | ✅ |
| deputados | espaços sobrando | 0 | 0 | ✅ |
| deputados | caracteres estranhos | 0 | 0 | ✅ |
| deputados | textos vazios | 0 | 0 | ✅ |
| deputados | linhas duplicadas | 2 | 0 | ✅ |
| deputados | 'S.PART.' usado como sigla | 4 | 0 | ✅ |
| deputados | colunas de data guardadas como texto | 0 | 0 | ✅ |
| deputados | colunas fora do padrão de nome | 5 | 0 | ✅ |
| proposicoes | espaços sobrando | 92 | 0 | ✅ |
| proposicoes | caracteres estranhos | 41 | 0 | ✅ |
| proposicoes | textos vazios | 0 | 0 | ✅ |
| proposicoes | linhas duplicadas | 0 | 0 | ✅ |
| proposicoes | 'S.PART.' usado como sigla | 0 | 0 | ✅ |
| proposicoes | colunas de data guardadas como texto | 1 | 0 | ✅ |
| proposicoes | colunas fora do padrão de nome | 3 | 0 | ✅ |
| votacoes | espaços sobrando | 29 | 0 | ✅ |
| votacoes | caracteres estranhos | 2 | 0 | ✅ |
| votacoes | textos vazios | 0 | 0 | ✅ |
| votacoes | linhas duplicadas | 0 | 0 | ✅ |
| votacoes | 'S.PART.' usado como sigla | 0 | 0 | ✅ |
| votacoes | colunas de data guardadas como texto | 2 | 0 | ✅ |
| votacoes | colunas fora do padrão de nome | 6 | 0 | ✅ |
| votos | espaços sobrando | 0 | 0 | ✅ |
| votos | caracteres estranhos | 0 | 0 | ✅ |
| votos | textos vazios | 0 | 0 | ✅ |
| votos | linhas duplicadas | 0 | 0 | ✅ |
| votos | 'S.PART.' usado como sigla | 0 | 0 | ✅ |
| votos | colunas de data guardadas como texto | 1 | 0 | ✅ |
| votos | colunas fora do padrão de nome | 8 | 0 | ✅ |
| partidos | chave repetida (id) | 0 | 0 | ✅ |
| deputados | chave repetida (id) | 230 | 0 | ✅ |
| proposicoes | chave repetida (id) | 0 | 0 | ✅ |
| votacoes | chave repetida (id) | 0 | 0 | ✅ |
| votos | chave repetida (id_votacao+deputado_id) | 0 | 0 | ✅ |
| deputados_partidos_historico | chave repetida (id_deputado+sigla_partido+sem_partido) | 0 | 0 | ✅ |
