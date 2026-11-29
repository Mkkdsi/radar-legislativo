# Relatório de qualidade dos dados — amostra

- **Extração:** 2026-11-27 · período completo 2026-06-01 a 2026-11-27 (180 dias)
- **Amostra analisada:** 2026-06-01 a 2026-06-30 (primeiros 30 dias)
- **Fonte:** arquivos da camada bronze (dados crus da API, sem alteração)

## Tamanho da amostra

| Tabela | Linhas | Colunas | Observação |
|---|---:|---:|---|
| deputados | 878 | 9 | cadastro completo da legislatura (sem filtro de data) |
| partidos | 21 | 4 | cadastro completo (sem filtro de data) |
| proposicoes | 605 | 8 | apresentadas na amostra (PL, PEC, PLP, MPV) |
| votacoes | 702 | 11 | realizadas na amostra |
| votos | 3,308 | 12 | votos individuais das votações da amostra |

## Problemas encontrados

Afetados = quantos registros têm o problema. Linhas com 0 afetados foram checadas e estão OK (ficam para registro).

### deputados

| # | Coluna | Problema | Afetados | % | Tratamento proposto |
|---|---|---|---:|---:|---|
| 1 | `email` | Valores nulos | 170 | 19.4% | Manter como nulo (ausência real de informação); não inventar valor. |
| 2 | `(linha inteira)` | Linhas duplicadas idênticas | 2 | 0.2% | Remover as cópias, mantendo 1 linha. |
| 3 | `id` | Mesmo id repetido: 1 linha por partido pelo qual o deputado passou na legislatura (histórico de filiação) | 228 | 26.0% | Manter 1 linha por deputado. Partido atual = o de `uriPartido` (igual em todas as linhas do mesmo id). Guardar o histórico na coluna `partidos_na_legislatura` (ex.: 'PP|UNIÃO'). |
| 4 | `siglaPartido` | Valor 'S.PART.' (sem partido) usado como sigla | 4 | 0.5% | Trocar por nulo e marcar `sem_partido` = verdadeiro. |
| 5 | `siglaPartido` | Sigla não existe na tabela de partidos<br><sub>ex.: PSC (13), PATRIOTA (9), PROS (3), PTB (1)</sub> | 26 | 3.0% | Manter a sigla (é histórica: partido extinto/fundido ou sem bancada hoje) e marcar com a coluna `partido_na_tabela_partidos` = falso. |
| 6 | `nome` | Mesmo deputado (id) com mais de um nome<br><sub>ex.: Paulo Soares/Paulo Soares Jornalista · Paulo Foletto/Paulo Folletto · Tenente Coronel Zucco/Zucco</sub> | 15 | 2.3% | Manter o nome da linha do partido atual. |
| 7 | `nome` | Mesmo nome com ids diferentes (homônimos) | 0 | 0.0% | Manter: o id é a chave, não o nome. |
| 8 | `uriPartido` | Partido atual (uriPartido) não está na tabela de partidos | 1 | 0.2% | Usar a sigla da própria linha como partido atual. |

### proposicoes

| # | Coluna | Problema | Afetados | % | Tratamento proposto |
|---|---|---|---:|---:|---|
| 1 | `ementa` | Espaços sobrando<br><sub>ex.: 'Denomina "Rodovia Engenheiro Paulinho Dalmaz" o trecho da ro' · 'Declara a profissão de Biólogo como  profissão da área da sa'</sub> | 8 | 1.3% | Remover espaços do início/fim e trocar espaços duplos por um só. |
| 2 | `ementa` | Caracteres estranhos/invisíveis<br><sub>ex.: 'Altera a Lei nº15.201, de 9 de setembro de 2025, que institu'</sub> | 1 | 0.2% | Trocar espaço não separável (\xa0) e quebras de linha/tabs por espaço comum; remover caracteres invisíveis. |
| 3 | `dataApresentacao` | Data guardada como texto: `9999-99-99T99:99` (605) | 605 | 100.0% | Converter para data/hora de verdade (datetime), com formato explícito. |
| 4 | `ano` | Ano diferente do ano da data de apresentação | 5 | 0.8% | Manter os dois: `ano` é o da numeração oficial. |
| 5 | `dataApresentacao` | Registro fora do período pedido | 0 | 0.0% | Remover se houver. |

### votacoes

| # | Coluna | Problema | Afetados | % | Tratamento proposto |
|---|---|---|---:|---:|---|
| 1 | `uriEvento` | Valores nulos | 77 | 11.0% | Manter como nulo (ausência real de informação); não inventar valor. |
| 2 | `proposicaoObjeto` | Valores nulos | 504 | 71.8% | Manter como nulo (ausência real de informação); não inventar valor. |
| 3 | `uriProposicaoObjeto` | Valores nulos | 504 | 71.8% | Manter como nulo (ausência real de informação); não inventar valor. |
| 4 | `aprovacao` | Valores nulos | 3 | 0.4% | Manter como nulo (ausência real de informação); não inventar valor. |
| 5 | `descricao` | Espaços sobrando<br><sub>ex.: 'Rejeitado o Requerimento de Retirada de Pauta. Resultado:  1' · 'Aprovado o Parecer da Relatora, Deputada Socorro Neri  (PP-A'</sub> | 9 | 1.3% | Remover espaços do início/fim e trocar espaços duplos por um só. |
| 6 | `descricao` | Caracteres estranhos/invisíveis<br><sub>ex.: 'Aprovado o Parecer. \r\nRetirado o voto em separado de autoria'</sub> | 1 | 0.1% | Trocar espaço não separável (\xa0) e quebras de linha/tabs por espaço comum; remover caracteres invisíveis. |
| 7 | `aprovacao` | Inteiro virou decimal (1.0) por causa de nulos | 699 | 99.6% | Converter para inteiro que aceita nulo (Int64) ou booleano, conforme o significado. |
| 8 | `data` | Data guardada como texto: `9999-99-99` (702) | 702 | 100.0% | Converter para data/hora de verdade (datetime), com formato explícito. |
| 9 | `dataHoraRegistro` | Data guardada como texto: `9999-99-99T99:99:99` (702) | 702 | 100.0% | Converter para data/hora de verdade (datetime), com formato explícito. |
| 10 | `uriProposicaoObjeto` | Votação sem proposição vinculada (sem URI) | 504 | 71.8% | Manter; campo `id_proposicao` fica nulo. |
| 11 | `uriProposicaoObjeto` | Votação de proposição que não está em proposições (nem no período completo: 198)<br><sub>ex.: tipos mais comuns: REQ (187), PL (10), REL (1)</sub> | 198 | 28.2% | Manter e marcar `proposicao_na_base` = falso. É esperado: votam-se proposições antigas e de outros tipos (REQ, PDL, PRL...), que não extraímos. |
| 12 | `id` | Votação sem votos individuais (votação simbólica) | 688 | 98.0% | Manter; criar coluna `nominal` (verdadeiro se tem votos). Não é erro: votação simbólica não registra voto por deputado. |
| 13 | `id` | Votação aparece na lista da API, mas o endereço dela dá 404 | 0 | 0.0% | Manter a votação (ela existe na listagem) e marcar `votos_indisponiveis` = verdadeiro; não contar como simbólica. |
| 14 | `dataHoraRegistro` | Registrada em dia diferente do campo `data` | 1 | 0.1% | Manter as duas: `data` é o dia da votação; `dataHoraRegistro` é quando foi lançada no sistema. Usar `data` nas análises. |
| 15 | `aprovacao` | Resultado (aprovada?) ausente | 3 | 0.4% | Converter 1/0 em verdadeiro/falso; manter nulo quando ausente. |
| 16 | `data` | Registro fora do período pedido | 0 | 0.0% | Remover se houver. |

### votos

| # | Coluna | Problema | Afetados | % | Tratamento proposto |
|---|---|---|---:|---:|---|
| 1 | `deputado_email` | Valores nulos | 93 | 2.8% | Manter como nulo (ausência real de informação); não inventar valor. |
| 2 | `dataRegistroVoto` | Data guardada como texto: `9999-99-99T99:99:99` (3308) | 3,308 | 100.0% | Converter para data/hora de verdade (datetime), com formato explícito. |
| 3 | `deputado_id` | Voto de deputado que não está em deputados | 0 | 0.0% | Manter o voto e marcar `deputado_na_tabela_deputados` = falso. |
| 4 | `idVotacao` | Voto de votação que não está em votações | 0 | 0.0% | Remover (voto sem votação não pode ser analisado). |
| 5 | `tipoVoto` | Valores de voto existentes (conferência)<br><sub>ex.: Sim (1914), Não (1372), Abstenção (9), Obstrução (7), Artigo 17 (6)</sub> | 0 | 0.0% | Manter os valores e criar `tipo_voto_padronizado` em minúsculas sem acento (sim, nao, abstencao, obstrucao, artigo_17). |
| 6 | `deputado_idLegislatura` | Voto de deputado fora da legislatura 57 | 0 | 0.0% | Investigar caso a caso. |
| 7 | `deputado_siglaPartido` | Partido no voto diferente do partido atual no cadastro<br><sub>ex.: PRD->PODE</sub> | 9 | 0.3% | Manter as duas: no voto é o partido NA DATA do voto (troca de partido é real). Usar o do voto para análises de votação. |

### todas

| # | Coluna | Problema | Afetados | % | Tratamento proposto |
|---|---|---|---:|---:|---|
| 1 | `uri, uriPartido, uriOrgao, uriEvento...` | Colunas de URL redundantes com os ids | 0 | - | Extrair os ids que faltam (id_orgao, id_evento, id_proposicao, id_partido) e manter as URIs só onde não há outra fonte do id. |

## Observações do período completo (fora da amostra)

- **33 votações** aparecem na listagem `/votacoes`, mas o endereço delas (`/votacoes/{id}` e `/votacoes/{id}/votos`) responde **404**: o erro é da fonte (confirmado repetindo a consulta). Nenhuma está na amostra de 30 dias. Tratamento: o mesmo do item "endereço dá 404" em votações.
- Só **52 de 4,280 votações** do período têm votos individuais. O restante é simbólico (comissões, requerimentos).

## Verificações sem problema na amostra

- **deputados:** nenhum caso de textos vazios, espaços sobrando, caracteres estranhos, acentuação corrompida, números como texto, tipos misturados.
- **partidos:** nenhum caso de nulos, textos vazios, espaços sobrando, caracteres estranhos, acentuação corrompida, números como texto, tipos misturados, linhas duplicadas, chave repetida (id).
- **proposicoes:** nenhum caso de nulos, textos vazios, acentuação corrompida, números como texto, tipos misturados, linhas duplicadas, chave repetida (id), formatos de data diferentes em `dataApresentacao`.
- **votacoes:** nenhum caso de textos vazios, acentuação corrompida, números como texto, tipos misturados, linhas duplicadas, chave repetida (id), formatos de data diferentes em `data`, formatos de data diferentes em `dataHoraRegistro`.
- **votos:** nenhum caso de textos vazios, espaços sobrando, caracteres estranhos, acentuação corrompida, números como texto, tipos misturados, linhas duplicadas, chave repetida (idVotacao+deputado_id), formatos de data diferentes em `dataRegistroVoto`.

## Tratamentos gerais (valem para todas as tabelas)

1. **Nomes de colunas:** minúsculas, sem acento, separadas por `_` (ex.: `dataApresentacao` → `data_apresentacao`, `deputado_.siglaUf` → `deputado_sigla_uf`).
2. **Textos:** remover espaços sobrando e caracteres invisíveis; texto vazio vira nulo.
3. **Datas:** converter para datetime de verdade.
4. **Duplicados:** remover, sempre registrando quantos saíram.
5. **Nada é apagado por falta de correspondência** (exceto voto sem votação): em vez disso, criamos colunas de marcação (verdadeiro/falso), para a análise decidir.
6. **Saída:** um arquivo por tabela em `data/silver/`, em Parquet e CSV.

## Decisões para aprovar

| # | Decisão | Proposta | Alternativa |
|---|---|---|---|
| A | Deputados com várias linhas (histórico de partidos) | 1 linha por deputado; partido atual vindo de `uriPartido`; histórico na coluna `partidos_na_legislatura` | Criar uma tabela extra `deputados_partidos` (1 linha por deputado × partido) |
| B | Siglas de partidos extintos (PSC, PROS, PTB, PATRIOTA) e `S.PART.` | Manter a sigla + coluna de marcação; `S.PART.` vira nulo + `sem_partido` | Remover esses registros (perderíamos deputados que exerceram mandato) |
| C | Votações de proposições fora da base (REQ, PLs antigos) | Manter + coluna `proposicao_na_base` | Remover (perderíamos ~28% das votações) |
| D | Votações com 404 na API | Manter + coluna `votos_indisponiveis` | Remover |
| E | `aprovacao` (1/0/nulo) | Booleano verdadeiro/falso, nulo quando ausente | Manter como número |
| F | Fuso horário das datas | Sem fuso (a API não informa; é horário de Brasília) | Marcar explicitamente como America/Sao_Paulo |
