"""
Lista de temas da Camada de IA e a correspondência com os temas oficiais da Câmara.

Por que um arquivo só para isso?
  - A MESMA lista é usada em três lugares: no prompt (o que a IA pode responder),
    na validação (o que aceitamos) e na concordância (comparação com a Câmara).
    Se cada lugar tivesse a sua cópia, cedo ou tarde elas ficariam diferentes.
  - Um teste confere que o prompt (prompts/classificacao_vN.md) traz exatamente
    estes códigos, nem mais nem menos.

O CÓDIGO (ex.: "tributacao") é o que vai para o banco: sem acento e sem espaço,
para não quebrar em filtros e comparações. O NOME é só para exibir.
"""

# código -> nome para exibir
TEMAS = {
    "tributacao": "Tributação",
    "orcamento_contas_publicas": "Orçamento e contas públicas",
    "economia_negocios": "Economia, negócios e consumidor",
    "trabalho_previdencia": "Trabalho e previdência",
    "saude": "Saúde",
    "educacao_cultura_esporte": "Educação, cultura e esporte",
    "seguranca_justica_criminal": "Segurança pública e justiça criminal",
    "direitos_assistencia_social": "Direitos humanos e assistência social",
    "meio_ambiente_clima": "Meio ambiente e clima",
    "agropecuaria": "Agropecuária e agronegócio",
    "energia_mineracao": "Energia e mineração",
    "saneamento": "Saneamento",
    "transporte_cidades": "Transporte e cidades",
    "tecnologia_ia_comunicacoes": "Tecnologia, IA e comunicações",
    "estado_politica_instituicoes": "Estado, política e instituições",
    "homenagens_datas": "Homenagens e datas comemorativas",
    "outros": "Outros",
}

CODIGOS_TEMAS = list(TEMAS)

# Valores aceitos para o grau de confiança (sem acento, pelo mesmo motivo dos códigos)
NIVEIS_CONFIANCA = ["alta", "media", "baixa"]

# -----------------------------------------------------------------------------
# Correspondência: tema oficial da Câmara (/proposicoes/{id}/temas) -> nossos temas.
# Alguns temas oficiais são largos e cobrem mais de um dos nossos (ex.: a Câmara
# não tem "tributação": impostos aparecem em "Finanças Públicas e Orçamento").
# Por isso cada tema oficial aponta para uma LISTA.
# -----------------------------------------------------------------------------
MAPA_TEMAS_OFICIAIS = {
    "Administração Pública": ["estado_politica_instituicoes"],
    "Agricultura, Pecuária, Pesca e Extrativismo": ["agropecuaria"],
    "Arte, Cultura e Religião": ["educacao_cultura_esporte"],
    "Cidades e Desenvolvimento Urbano": ["transporte_cidades", "saneamento"],
    "Ciência, Tecnologia e Inovação": ["tecnologia_ia_comunicacoes"],
    "Ciências Exatas e da Terra": ["tecnologia_ia_comunicacoes"],
    "Ciências Sociais e Humanas": ["educacao_cultura_esporte"],
    "Comunicações": ["tecnologia_ia_comunicacoes"],
    "Defesa e Segurança": ["seguranca_justica_criminal", "estado_politica_instituicoes"],
    "Direito Civil e Processual Civil": ["estado_politica_instituicoes"],
    "Direito Constitucional": ["estado_politica_instituicoes"],
    "Direito e Defesa do Consumidor": ["economia_negocios"],
    "Direito e Justiça": ["estado_politica_instituicoes", "seguranca_justica_criminal"],
    "Direito Penal e Processual Penal": ["seguranca_justica_criminal"],
    "Direitos Humanos e Minorias": ["direitos_assistencia_social"],
    "Economia": ["economia_negocios", "tributacao"],
    "Educação": ["educacao_cultura_esporte"],
    "Energia, Recursos Hídricos e Minerais": ["energia_mineracao", "saneamento"],
    "Esporte e Lazer": ["educacao_cultura_esporte"],
    "Estrutura Fundiária": ["agropecuaria"],
    "Finanças Públicas e Orçamento": ["orcamento_contas_publicas", "tributacao"],
    "Homenagens e Datas Comemorativas": ["homenagens_datas"],
    "Indústria, Comércio e Serviços": ["economia_negocios"],
    "Meio Ambiente e Desenvolvimento Sustentável": ["meio_ambiente_clima"],
    "Política, Partidos e Eleições": ["estado_politica_instituicoes"],
    "Previdência e Assistência Social": ["trabalho_previdencia", "direitos_assistencia_social"],
    "Processo Legislativo e Atuação Parlamentar": ["estado_politica_instituicoes"],
    "Relações Internacionais e Comércio Exterior": ["estado_politica_instituicoes",
                                                    "economia_negocios"],
    "Saúde": ["saude"],
    "Trabalho e Emprego": ["trabalho_previdencia"],
    "Turismo": ["economia_negocios"],
    "Viação, Transporte e Mobilidade": ["transporte_cidades"],
}


def traduzir_temas_oficiais(temas_oficiais):
    """Converte a lista de temas oficiais da Câmara nos nossos códigos.

    `temas_oficiais`: lista de dicionários como a API devolve
    ({"codTema": 43, "tema": "Direito Penal...", "relevancia": 0}).
    Devolve um conjunto de códigos. Tema oficial desconhecido é ignorado.
    """
    codigos = set()
    for tema in temas_oficiais:
        codigos.update(MAPA_TEMAS_OFICIAIS.get(tema.get("tema"), []))
    return codigos


def concordancia(tema_principal, temas_oficiais):
    """Compara o tema principal da IA com os temas oficiais da Câmara.

    Devolve None quando a Câmara não tem tema (não dá para comparar). Senão:
      - "ampla" (métrica principal): o tema da IA está entre QUALQUER um dos temas
        oficiais, já traduzidos para a nossa lista;
      - "estrita": o tema da IA corresponde ao tema oficial MAIS relevante
        (relevancia 0 = o mais importante; 1, 2... vêm depois).
        No piloto, a Câmara quase sempre dá relevancia 0 a TODOS os temas (empate).
        Com empate não existe "o mais relevante", então "estrita" fica None
        (não dá para medir) em vez de fingir um sim ou não.
    """
    if not temas_oficiais:
        return None
    menor = min(t.get("relevancia") or 0 for t in temas_oficiais)
    principais = [t for t in temas_oficiais if (t.get("relevancia") or 0) == menor]
    estrita = None
    if len(principais) == 1:
        estrita = tema_principal in traduzir_temas_oficiais(principais)
    return {"ampla": tema_principal in traduzir_temas_oficiais(temas_oficiais),
            "estrita": estrita}
