"""
Envio da bronze de cada execução para o Supabase Storage (bucket privado "bronze").

Por quê? No GitHub Actions, o computador que roda a rotina é apagado no final.
Sem esta cópia, os dados brutos de cada dia se perderiam.

Usa a API HTTP do Storage com a biblioteca requests (a mesma da extração):
    POST {SUPABASE_URL}/storage/v1/object/{bucket}/{caminho}

SEGURANÇA: a chave secreta vem do .env (no seu computador) ou dos Secrets do
GitHub. Ela só vai no cabeçalho da requisição; nunca é impressa nem gravada em log.
"""
import os
import time

import requests

from src import config
from src.banco import ErroConfiguracao


class ErroStorage(Exception):
    """O Storage recusou o envio (bucket inexistente, chave errada, arquivo grande demais...)."""


def esta_no_github_actions():
    """O GitHub Actions sempre define GITHUB_ACTIONS=true nos computadores dele."""
    return os.getenv("GITHUB_ACTIONS") == "true"


def ler_config_storage():
    """Devolve (url, chave) do Supabase, ou None se não estiver configurado.

    As mensagens de erro descrevem o problema SEM mostrar a chave.
    """
    if config.ARQUIVO_ENV.exists():
        from dotenv import load_dotenv
        load_dotenv(config.ARQUIVO_ENV)
    url = os.getenv(config.VARIAVEL_SUPABASE_URL, "").strip().rstrip("/")
    chave = os.getenv(config.VARIAVEL_SUPABASE_CHAVE, "").strip()
    if not url and not chave:
        return None
    if not url or not chave:
        falta = config.VARIAVEL_SUPABASE_URL if not url else config.VARIAVEL_SUPABASE_CHAVE
        raise ErroConfiguracao(f"Só metade da configuração do Storage: falta {falta}.")
    if not url.startswith("https://"):
        raise ErroConfiguracao(f"{config.VARIAVEL_SUPABASE_URL} deve começar com https:// "
                               "(é a Project URL, ex.: https://xxxx.supabase.co).")
    if "COLE_AQUI" in chave or "COLE_AQUI" in url:
        raise ErroConfiguracao("A configuração do Storage ainda tem o texto modelo do .env.example.")
    return url, chave


def cabecalhos(chave):
    """Cabeçalhos de autenticação.

    As chaves novas do Supabase (sb_secret_...) vão só no cabeçalho "apikey".
    As antigas (service_role) são um JWT (começam com "eyJ") e também vão no
    "Authorization: Bearer".
    """
    cab = {"apikey": chave, "x-upsert": "true"}  # x-upsert: se já existir, substitui
    if chave.startswith("eyJ"):
        cab["Authorization"] = f"Bearer {chave}"
    return cab


def caminho_no_bucket(arquivo, base=None):
    """Caminho do arquivo dentro do bucket = caminho relativo a data/bronze.

    Ex.: data/bronze/incremental/2026-11-29_execucao_3/votos_2026-11-29_10d.json
         -> incremental/2026-11-29_execucao_3/votos_2026-11-29_10d.json
    """
    base = base or config.PASTA_BRONZE
    return arquivo.relative_to(base).as_posix()


def esconder(texto, chave):
    """Por garantia: se a chave aparecer em algum texto de erro, vira ***."""
    return str(texto).replace(chave, "***") if chave else str(texto)


def enviar_arquivo(sessao, url, chave, caminho, conteudo, tentativas=3):
    """Envia UM arquivo. Tenta de novo em erros temporários (conexão, 429, 5xx)."""
    endereco = f"{url}/storage/v1/object/{config.BUCKET_BRONZE}/{caminho}"
    cab = {**cabecalhos(chave), "Content-Type": "application/json"}
    for tentativa in range(1, tentativas + 1):
        try:
            resposta = sessao.post(endereco, data=conteudo, headers=cab, timeout=120)
        except (requests.ConnectionError, requests.Timeout):
            if tentativa == tentativas:
                raise
            time.sleep(5 * tentativa)
            continue
        if resposta.status_code in (200, 201):
            return
        if (resposta.status_code == 429 or resposta.status_code >= 500) and tentativa < tentativas:
            time.sleep(5 * tentativa)
            continue
        # Erro definitivo: explica em português o caso mais comum de cada código
        dicas = {400: "o bucket existe? (Storage > bucket 'bronze')",
                 401: "a chave secreta está certa?", 403: "a chave secreta está certa?",
                 404: "o bucket 'bronze' existe?", 413: "arquivo maior que o limite do bucket"}
        detalhe = esconder(resposta.text[:300], chave)
        raise ErroStorage(f"HTTP {resposta.status_code} ao enviar {caminho} "
                          f"({dicas.get(resposta.status_code, 'veja o detalhe')}): {detalhe}")


def enviar_pasta(pasta, log, configuracao, sessao=None):
    """Envia todos os arquivos .json de uma pasta da bronze. Devolve os caminhos no bucket."""
    url, chave = configuracao
    sessao = sessao or requests.Session()
    arquivos = sorted(pasta.glob("*.json"))
    enviados = []
    for arquivo in arquivos:
        caminho = caminho_no_bucket(arquivo)
        enviar_arquivo(sessao, url, chave, caminho, arquivo.read_bytes())
        enviados.append(caminho)
    total_mb = sum(a.stat().st_size for a in arquivos) / 1024 / 1024
    log.info("Storage: %d arquivo(s) (%.1f MB) enviados para o bucket '%s' em %s/",
             len(enviados), total_mb, config.BUCKET_BRONZE, caminho_no_bucket(pasta))
    return enviados


def enviar_bronze(pasta, log):
    """Copia a bronze da execução para o Storage.

    No GitHub Actions é OBRIGATÓRIO (sem isso a bronze se perderia).
    No seu computador é opcional: se o .env não tiver as variáveis, só avisa,
    porque a bronze já fica guardada em data/bronze.
    Devolve o caminho da pasta no bucket, ou None se não enviou.
    """
    configuracao = ler_config_storage()
    if configuracao is None:
        if esta_no_github_actions():
            raise ErroConfiguracao(f"Faltam os Secrets {config.VARIAVEL_SUPABASE_URL} e "
                                   f"{config.VARIAVEL_SUPABASE_CHAVE} no GitHub.")
        log.warning("Storage não configurado no .env: a bronze ficou só em %s.",
                    pasta.relative_to(config.RAIZ).as_posix())
        return None
    enviar_pasta(pasta, log, configuracao)
    return f"{config.BUCKET_BRONZE}/{caminho_no_bucket(pasta)}"
