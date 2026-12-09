"""
Cria (ou atualiza) um usuário do banco SOMENTE LEITURA.

Uso (rode no SEU terminal, não peça para outra pessoa rodar e copiar a saída):
    python -m src.usuario_leitura --usuario leitor_n8n
    python -m src.usuario_leitura --usuario leitor_professores

O que acontece:
  1. Gera uma senha forte e aleatória.
  2. Cria o usuário, se ainda não existir, e define a senha. Rodar de novo TROCA a senha
     (é assim que se "recupera" uma senha perdida).
  3. Aplica as permissões de sql/usuario_leitura.sql (só SELECT em silver, gold, controle e historico).
  4. Confere no banco que ele lê e NÃO escreve.
  5. Mostra os dados de conexão UMA vez na tela. A senha não é gravada em arquivo nem no log.

Por que a senha vai para o banco já "embaralhada" (SCRAM)?
  O banco pode registrar comandos como ALTER ROLE no log dele. Se a senha fosse em texto,
  ficaria nesse log. Mandamos só o verificador SCRAM-SHA-256 (o mesmo que o comando
  \\password do psql calcula no seu computador): com ele o banco confere a senha, mas não
  dá para descobrir a senha a partir dele.
"""
import argparse
import base64
import hashlib
import hmac
import re
import secrets
from urllib.parse import unquote, urlsplit

from sqlalchemy import text

from src import config

ARQUIVO_SQL = config.PASTA_SQL / "usuario_leitura.sql"
SCHEMAS_LEITURA = ["silver", "gold", "controle", "historico"]
ITERACOES_SCRAM = 4096  # o mesmo padrão do PostgreSQL

# Só letras minúsculas, números e "_": o nome entra no SQL, então não aceitamos nada além disso
_NOME_VALIDO = re.compile(r"^[a-z_][a-z0-9_]{2,40}$")


def validar_nome(usuario):
    if not _NOME_VALIDO.match(usuario or ""):
        raise ValueError("Nome inválido: use de 3 a 41 letras minúsculas, números ou '_', "
                         "começando por letra.")
    if usuario.startswith("pg_") or usuario in ("postgres", "authenticator", "anon",
                                                "authenticated", "service_role"):
        raise ValueError(f"'{usuario}' é um nome reservado do PostgreSQL/Supabase.")
    return usuario


def gerar_senha():
    """32 caracteres aleatórios (letras, números, '-' e '_'): fortes e fáceis de colar."""
    return secrets.token_urlsafe(24)


def verificador_scram(senha, sal=None, iteracoes=ITERACOES_SCRAM):
    """Calcula o verificador SCRAM-SHA-256 que o PostgreSQL guarda no lugar da senha."""
    sal = sal if sal is not None else secrets.token_bytes(16)
    salgada = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), sal, iteracoes)
    chave_cliente = hmac.new(salgada, b"Client Key", hashlib.sha256).digest()
    chave_guardada = hashlib.sha256(chave_cliente).digest()
    chave_servidor = hmac.new(salgada, b"Server Key", hashlib.sha256).digest()
    b64 = lambda b: base64.b64encode(b).decode("ascii")
    return (f"SCRAM-SHA-256${iteracoes}:{b64(sal)}"
            f"${b64(chave_guardada)}:{b64(chave_servidor)}")


def dados_conexao(url, usuario):
    """Host, porta, banco e o nome de login do novo usuário (sem a senha da URL original).

    No Supabase, pelo pooler (host *.pooler.supabase.com), o login leva o id do projeto:
    'postgres.abcd' vira 'leitor_n8n.abcd'. Na conexão direta é só o nome.
    """
    partes = urlsplit(url)
    login_admin = unquote(partes.username or "")
    sufixo = login_admin.split(".", 1)[1] if "." in login_admin else ""
    return {
        "host": partes.hostname,
        "porta": partes.port or 5432,
        "banco": (partes.path or "/postgres").lstrip("/") or "postgres",
        "usuario": f"{usuario}.{sufixo}" if sufixo else usuario,
    }


def criar_ou_atualizar(conexao, usuario, verificador):
    """Cria o usuário se não existir e define a senha. Devolve True se foi criado agora."""
    existe = conexao.execute(text("SELECT 1 FROM pg_roles WHERE rolname = :u"),
                             {"u": usuario}).scalar() is not None
    if not existe:
        conexao.execute(text(f'CREATE ROLE "{usuario}" LOGIN'))
    # format(%L) põe o verificador entre aspas com segurança; o nome já foi validado.
    # CAST(... AS text): format() aceita qualquer tipo, e sem o tipo o Postgres recusa o parâmetro.
    comando = conexao.execute(text("SELECT format('ALTER ROLE %I WITH LOGIN PASSWORD %L', "
                                   "CAST(:u AS text), CAST(:v AS text))"),
                              {"u": usuario, "v": verificador}).scalar()
    # o verificador tem ':' (ex.: '4096:sal'): sem escapar, o text() acha que é um parâmetro
    conexao.execute(text(comando.replace(":", r"\:")))
    return not existe


def aplicar_permissoes(conexao, usuario):
    from src.banco import executar_script_sql
    executar_script_sql(conexao, ARQUIVO_SQL, usuario=f'"{usuario}"')


def conferir_permissoes(conexao, usuario):
    """Lista de problemas (vazia = ok): precisa LER e não pode ESCREVER nem CRIAR."""
    problemas = []
    for schema in SCHEMAS_LEITURA:
        if not conexao.execute(text("SELECT has_schema_privilege(:u, :s, 'USAGE')"),
                               {"u": usuario, "s": schema}).scalar():
            problemas.append(f"não enxerga o schema {schema}")
        if conexao.execute(text("SELECT has_schema_privilege(:u, :s, 'CREATE')"),
                           {"u": usuario, "s": schema}).scalar():
            problemas.append(f"pode CRIAR tabelas em {schema}")
    linhas = conexao.execute(text(
        "SELECT table_schema || '.' || table_name AS t, "
        "has_table_privilege(:u, quote_ident(table_schema) || '.' || quote_ident(table_name), "
        "'SELECT') AS le, "
        "has_table_privilege(:u, quote_ident(table_schema) || '.' || quote_ident(table_name), "
        "'INSERT,UPDATE,DELETE,TRUNCATE') AS escreve "
        "FROM information_schema.tables "
        "WHERE table_schema = ANY(:s) AND table_type = 'BASE TABLE'"),
        {"u": usuario, "s": SCHEMAS_LEITURA}).mappings().all()
    for l in linhas:
        if not l["le"]:
            problemas.append(f"não lê {l['t']}")
        if l["escreve"]:
            problemas.append(f"pode ESCREVER em {l['t']}")
    if conexao.execute(text("SELECT has_schema_privilege(:u, 'public', 'CREATE')"),
                       {"u": usuario}).scalar():
        problemas.append("pode CRIAR tabelas no schema public")
    if not linhas:
        problemas.append("nenhuma tabela encontrada nos schemas da entrega")
    return problemas, len(linhas)


def main():
    from src.banco import ErroConfiguracao, criar_engine, diagnosticar, ler_url_banco, mascarar

    parser = argparse.ArgumentParser(description="Cria/atualiza um usuário somente leitura.")
    parser.add_argument("--usuario", required=True,
                        help="ex.: leitor_n8n ou leitor_professores")
    args = parser.parse_args()
    try:
        usuario = validar_nome(args.usuario)
        url = ler_url_banco()
    except (ValueError, ErroConfiguracao) as erro:
        raise SystemExit(f"Erro: {erro}")

    senha = gerar_senha()
    try:
        with criar_engine(url).begin() as conexao:  # tudo numa transação: ou tudo, ou nada
            criado = criar_ou_atualizar(conexao, usuario, verificador_scram(senha))
            aplicar_permissoes(conexao, usuario)
            problemas, n_tabelas = conferir_permissoes(conexao, usuario)
            if problemas:
                raise RuntimeError("Permissões erradas: " + "; ".join(problemas))
    except Exception as erro:
        print("Falhou (nada foi alterado):", mascarar(f"{type(erro).__name__}: {erro}", url))
        print("Diagnóstico:", diagnosticar(erro))
        raise SystemExit(1)

    d = dados_conexao(url, usuario)
    print(f"\nUsuário {'criado' if criado else 'atualizado (senha NOVA)'}: {usuario}")
    print(f"Conferido: lê {n_tabelas} tabelas de {', '.join(SCHEMAS_LEITURA)} e não escreve.\n")
    print("Dados de conexão (copie AGORA; a senha não aparece de novo):")
    print(f"  Host:    {d['host']}")
    print(f"  Porta:   {d['porta']}")
    print(f"  Banco:   {d['banco']}")
    print(f"  Usuário: {d['usuario']}")
    print(f"  Senha:   {senha}")
    print("  SSL:     obrigatório (require)\n")
    print("Perdeu a senha? Rode o mesmo comando de novo: ele gera outra.")


if __name__ == "__main__":
    main()
