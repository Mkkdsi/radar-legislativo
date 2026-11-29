"""
Testes do SQL do upsert, SEM conectar no banco: conferimos o texto do comando.
(O comportamento no banco de verdade é conferido no ensaio em silver_teste.)
"""
from src.carga import COLUNAS_RECALCULADAS, montar_sql_upsert, sql_recalculos

TIPOS = {"id": "bigint", "nome": "text", "ativo": "boolean", "marca": "boolean"}


def test_upsert_insere_ou_atualiza_pela_chave():
    sql = montar_sql_upsert("silver", "teste", ["id", "nome", "ativo"], ["id"], TIPOS)
    assert 'INSERT INTO silver."teste" AS t ("id", "nome", "ativo")' in sql
    assert 'FROM silver."_stg_teste"' in sql
    assert 'ON CONFLICT ("id") DO UPDATE' in sql
    # a chave não é "atualizada"; as outras colunas sim
    assert '"id" = EXCLUDED' not in sql
    assert '"nome" = EXCLUDED."nome"' in sql and '"ativo" = EXCLUDED."ativo"' in sql
    # atualizado_em muda na atualização; carregado_em nunca é tocado
    assert "atualizado_em = now()" in sql and "carregado_em" not in sql


def test_upsert_so_atualiza_quando_algum_valor_mudou():
    sql = montar_sql_upsert("silver", "teste", ["id", "nome"], ["id"], TIPOS)
    assert 'WHERE (t."nome") IS DISTINCT FROM (EXCLUDED."nome")' in sql


def test_upsert_converte_para_o_tipo_da_tabela_final():
    sql = montar_sql_upsert("silver", "teste", ["id", "nome"], ["id"], TIPOS)
    assert '"id"::bigint, "nome"::text' in sql


def test_upsert_nao_mexe_nas_colunas_recalculadas():
    sql = montar_sql_upsert("silver", "teste", ["id", "nome", "marca"], ["id"], TIPOS,
                            nao_atualizar=["marca"])
    assert '"marca" = EXCLUDED' not in sql          # não é sobrescrita
    assert 't."marca"' not in sql                    # nem conta como "mudou"
    assert '"marca"::boolean' in sql                 # mas entra nas linhas novas


def test_upsert_com_chave_composta_e_sem_colunas_para_atualizar():
    sql = montar_sql_upsert("silver", "teste", ["id", "nome"], ["id", "nome"], TIPOS)
    assert 'ON CONFLICT ("id", "nome") DO NOTHING' in sql


def test_recalculos_cobrem_todas_as_colunas_recalculadas():
    esperadas = {f"{t}.{c}" for t, colunas in COLUNAS_RECALCULADAS.items() for c in colunas}
    assert set(sql_recalculos("silver")) == esperadas
