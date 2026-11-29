"""
Conexão com o banco (Supabase / PostgreSQL), usada pela carga e pela tabela de controle.

A connection string vem do arquivo .env (variável DATABASE_URL), que NÃO vai para
o GitHub. No GitHub Actions, a mesma variável vem dos "Secrets" do repositório.

SEGURANÇA: a connection string e a senha nunca são impressas. Toda mensagem
de erro passa por mascarar() antes de ir para a tela ou para o log.
"""
import os
import re
import ssl
from urllib.parse import unquote

from dotenv import load_dotenv
# O Windows deste computador (Controle Inteligente de Aplicativos) bloqueia as partes
# compiladas (.pyd) do SQLAlchemy. Por isso ele foi instalado em Python puro
# (ver "Carga no Supabase" no README). O driver pg8000 também é Python puro.
from sqlalchemy import create_engine, text

from src import config


class ErroConfiguracao(Exception):
    """Problema no .env (variável ausente, vazia ou em formato inesperado)."""


# =============================================================================
# CONNECTION STRING (lida do .env ou do ambiente, nunca mostrada)
# =============================================================================

def ler_url_banco():
    """Lê a connection string e faz checagens básicas.

    Ordem: se existir um .env, ele é lido (no seu computador). Se não existir
    (no GitHub Actions), vale a variável de ambiente que o próprio Actions cria
    a partir do Secret. As mensagens de erro descrevem o problema SEM mostrar o valor.
    """
    if config.ARQUIVO_ENV.exists():
        load_dotenv(config.ARQUIVO_ENV)  # coloca as variáveis do .env no ambiente
    url = os.getenv(config.VARIAVEL_BANCO, "").strip()

    if not url:
        raise ErroConfiguracao(f"A variável {config.VARIAVEL_BANCO} não existe ou está vazia "
                               "(no .env ou nos Secrets do GitHub).")
    if "COLE_AQUI" in url:
        raise ErroConfiguracao(f"{config.VARIAVEL_BANCO} ainda tem o texto modelo. Cole a "
                               "connection string e SALVE o arquivo (Ctrl+S).")
    if not url.startswith(("postgresql://", "postgres://", "postgresql+psycopg://")):
        raise ErroConfiguracao(f"{config.VARIAVEL_BANCO} não começa com postgresql://. "
                               "No Supabase, copie a connection string do tipo URI.")
    if "[" in url or "]" in url:
        raise ErroConfiguracao("A connection string tem colchetes [ ]. O modelo do Supabase "
                               "mostra [YOUR-PASSWORD]: troque TUDO, inclusive os colchetes, "
                               "pela senha.")
    return url


def senha_da_url(url):
    """Pega a senha de dentro da URL (entre 'usuario:' e o último '@').

    Só serve para mascarar() saber o que esconder; nunca é impressa.
    """
    achado = re.search(r"://[^:/@]+:(.*)@[^@]*$", url)
    return achado.group(1) if achado else None


def mascarar(texto, url):
    """Troca a URL inteira e a senha (pura e decodificada) por *** num texto."""
    texto = str(texto)
    senha = senha_da_url(url)
    for segredo in [url, senha, unquote(senha) if senha else None]:
        if segredo:
            texto = texto.replace(segredo, "***")
    return texto


def diagnosticar(erro):
    """Explica em linguagem simples os erros de conexão mais comuns."""
    msg = str(erro).lower()
    if "password authentication failed" in msg:
        return ("Senha recusada pelo banco. Causas comuns: (1) senha digitada errada; "
                "(2) a senha tem caracteres especiais (@ : / ? # [ ] % & + espaço) que precisam "
                "ser codificados (percent-encode) dentro da URL; (3) usuário errado: no Session "
                "pooler o usuário é 'postgres.<id-do-projeto>', não só 'postgres'.")
    if "could not translate host name" in msg or "name or service not known" in msg \
            or "getaddrinfo failed" in msg:
        return ("Endereço do servidor não encontrado. Confira se a URL foi colada inteira e se "
                "há internet. Se a senha tiver '@', o endereço pode ter sido 'cortado' no lugar "
                "errado: codifique o '@' da senha como %40.")
    if "certificate verify failed" in msg:
        if not config.ARQUIVO_CA_BANCO.exists():
            return ("A conexão criptografada não conseguiu confirmar o certificado do servidor "
                    "(a senha NÃO foi recusada; o problema é antes disso). Baixe o certificado "
                    "no Supabase (Database Settings > SSL Configuration > Download certificate) "
                    f"e salve em {config.ARQUIVO_CA_BANCO}.")
        return ("Mesmo com o certificado do Supabase, o servidor não foi confirmado. "
                "Confira se o arquivo baixado é o do seu projeto.")
    if "timeout" in msg or "timed out" in msg:
        return "O servidor não respondeu a tempo (rede/firewall ou projeto pausado no Supabase)."
    if "tenant or user not found" in msg:
        return ("O pooler não reconheceu o usuário/projeto. No Session pooler o usuário deve "
                "ser 'postgres.<id-do-projeto>'. Copie a URI de novo no painel do Supabase.")
    if "invalid" in msg and ("dsn" in msg or "url" in msg or "port" in msg):
        return ("A connection string está em formato inválido. Se a senha tiver caracteres "
                "especiais (@ : / ? #), codifique-os (percent-encode).")
    return "Erro não identificado automaticamente; veja a mensagem (já mascarada) acima."


# =============================================================================
# CONEXÃO
# =============================================================================

def criar_contexto_ssl():
    """Prepara a criptografia da conexão, conferindo o certificado do servidor.

    O Supabase assina o certificado do banco com uma autoridade própria, que não
    vem instalada no Windows. Se o arquivo dessa autoridade (config.ARQUIVO_CA_BANCO)
    existir, mandamos o Python confiar nela também.
    """
    contexto = ssl.create_default_context()
    if config.ARQUIVO_CA_BANCO.exists():
        contexto.load_verify_locations(cafile=config.ARQUIVO_CA_BANCO)
    return contexto


def criar_engine(url):
    """Cria o 'motor' do SQLAlchemy, que abre as conexões com o banco.

    Driver: pg8000, escrito só em Python (sem .dll, então o Windows não bloqueia).
    Para isso, o prefixo vira 'postgresql+pg8000://'.
    Criptografia: o pg8000 não entende '?sslmode=' na URL; por isso tiramos os
    parâmetros da URL e passamos um 'contexto SSL' do Python, que criptografa a
    conexão e confere o certificado do servidor.
    """
    url_driver = re.sub(r"^postgres(ql)?(\+\w+)?://", "postgresql+pg8000://", url)
    url_driver = re.sub(r"\?[^@]*$", "", url_driver)  # remove ?sslmode=... do fim
    argumentos = {"ssl_context": criar_contexto_ssl(), "timeout": 60}
    # hide_parameters=True: o SQLAlchemy não copia os valores inseridos nas mensagens de erro
    return create_engine(url_driver, connect_args=argumentos, pool_pre_ping=True,
                         hide_parameters=True)


def testar_conexao(engine):
    """SELECT version(): a consulta mais simples possível. Devolve a versão do PostgreSQL."""
    with engine.connect() as conexao:
        return conexao.execute(text("SELECT version()")).scalar()


def executar_script_sql(conexao, caminho, **nomes):
    """Roda um arquivo .sql, trocando {controle}, {silver}... pelos nomes de schema.

    O driver pg8000 roda um comando por vez; por isso o arquivo é dividido no ';'.
    (Os nossos .sql não têm ';' dentro de textos, então a divisão é segura.)
    """
    script = caminho.read_text(encoding="utf-8").format(**nomes)
    # Tira as linhas de comentário (--) antes de dividir
    script = "\n".join(l for l in script.splitlines() if not l.strip().startswith("--"))
    for comando in script.split(";"):
        if comando.strip():
            conexao.execute(text(comando))


def tabela_existe(conexao, schema, nome):
    return conexao.execute(text(
        "SELECT to_regclass(:nome) IS NOT NULL"), {"nome": f'{schema}."{nome}"'}).scalar()
