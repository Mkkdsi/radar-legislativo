"""
Posição dos partidos em DUAS camadas (tela "Quem decide" do dashboard).

1) IDEOLOGIA (o que especialistas dizem que o partido defende)
   Fonte: Bolognesi, B.; Ribeiro, E.; Codato, A.; Silva, B. F. "O desaparecimento do centro
   ideológico no sistema partidário brasileiro: a classificação mais atualizada dos experts".
   Opinião Pública, Campinas, v. 31, e31120, 2025. https://doi.org/10.1590/1807-0191202531120
   Pesquisa com cientistas políticos: nota de 0 (extrema esquerda) a 10 (extrema direita).

   Usamos a MÉDIA DE 2022 da Tabela 1 (p. 12-13, conferida no PDF), e não a "média ponderada":
   conferimos que a ponderada é a nota de 2022 vezes o MESMO fator (1,0304) para todos os
   partidos; ela só empurra para cima quem está perto de um corte (PSD, Republicanos e União
   mudariam de faixa). A nota de 2022 é a medida real da pesquisa.

   Faixas do próprio artigo (p. 13). Juntamos só as pontas, porque o rótulo "extrema" no
   artigo é apenas numérico e, no painel, soaria como acusação:
     Esquerda        até 3,00     (extrema esquerda + esquerda no artigo)
     Centro-esquerda 3,01 a 4,49
     Centro          4,50 a 5,50  (VAZIA: é o achado do artigo; mostramos vazia de propósito)
     Centro-direita  5,51 a 7,00
     Direita         acima de 7   (direita + extrema direita no artigo)

   Casos posteriores à pesquisa:
     - PRD (fusão PTB + Patriota, 2023): média das notas de 2022 dos dois, o mesmo método
       que o artigo descreve para fusões.
     - MISSÃO (registro no TSE em 04/11/2025): "Fora da pesquisa" (autodeclarado de direita).
   Siglas do artigo -> API da Câmara: SDD = Solidariedade, CDD = Cidadania, REP = Republicanos,
   PROGRE = PP (Progressistas), UNIAO = União.

2) COMPORTAMENTO (como o partido vota de fato), medido pelo voto, sem opinião:
   governismo = % dos votos sim/não dos deputados do partido iguais à orientação do Governo,
   nas votações nominais do Plenário em que o Governo orientou Sim ou Não.
     Base do governo  >= 85%
     Independente     40% a 85%
     Oposição         < 40%
     Dados insuficientes: menos de 50 votos nessas votações.
"""

FONTE = ("Bolognesi, Ribeiro, Codato e Silva (2025), “O desaparecimento do centro ideológico no "
         "sistema partidário brasileiro”, Opinião Pública v. 31: média de 2022 da nota de 0 "
         "(esquerda) a 10 (direita) dada por cientistas políticos")

_PTB, _PATRIOTA = 7.72, 8.60

# sigla da API da Câmara -> média de 2022 (Tabela 1)
NOTAS = {
    "PSTU": 0.51, "PCO": 0.55, "PCB": 0.69, "PSOL": 1.41, "UP": 1.63, "PCdoB": 1.78, "PT": 2.68,
    "PSB": 3.59, "REDE": 3.69, "PDT": 3.86, "PV": 4.12,
    "SOLIDARIEDADE": 6.01, "CIDADANIA": 6.17, "AVANTE": 6.47, "MDB": 6.50, "PMN": 6.74,
    "PSDB": 6.76, "PSD": 6.94, "PMB": 7.29, "PODE": 7.44, "PROS": 7.45, "PRTB": 7.49,
    "AGIR": 7.55, "PTB": _PTB, "PP": 8.15, "DC": 8.21, "REPUBLICANOS": 8.33, "PSC": 8.41,
    "UNIÃO": 8.49, "PATRIOTA": _PATRIOTA, "NOVO": 8.67, "PL": 8.80,
    "PRD": round((_PTB + _PATRIOTA) / 2, 2),  # fusão PTB + Patriota (2023)
}
# Média ponderada publicada (só para documentar a conferência; não é usada)
FATOR_PONDERADA = 1.0304

# Partidos fora da pesquisa, com a posição que eles mesmos declaram (só informativo)
FORA_DA_PESQUISA = {"MISSÃO": "autodeclarado de direita; registro no TSE em 04/11/2025"}
ROTULO_FORA = "Fora da pesquisa"

FAIXAS = [(3.00, "Esquerda"), (4.49, "Centro-esquerda"), (5.50, "Centro"),
          (7.00, "Centro-direita"), (10.0, "Direita")]
GRUPOS = [nome for _, nome in FAIXAS]

# Federações registradas no TSE para 2026 (consultado em 08/12/2026:
# https://www.tse.jus.br/partidos/federacoes-registradas-no-tse). A presença do Avante na
# Renovação Solidária aparece em uma fonte e não em outras: fica de fora até confirmar.
FEDERACOES = {
    "PT": "Fe Brasil", "PCdoB": "Fe Brasil", "PV": "Fe Brasil",
    "PSOL": "PSOL-Rede", "REDE": "PSOL-Rede",
    "PSDB": "PSDB-Cidadania", "CIDADANIA": "PSDB-Cidadania",
    "UNIÃO": "União Progressista", "PP": "União Progressista",
    "PRD": "Renovação Solidária", "SOLIDARIEDADE": "Renovação Solidária",
}

CORTE_BASE = 85.0
CORTE_OPOSICAO = 40.0
MIN_VOTOS_COMPORTAMENTO = 50
COMPORTAMENTOS = ["Base do governo", "Independente", "Oposição"]
SEM_DADOS = "Dados insuficientes"


def grupo_da_nota(nota):
    if nota is None:
        return ROTULO_FORA
    for limite, nome in FAIXAS:
        if nota <= limite:
            return nome
    return FAIXAS[-1][1]


def grupo(sigla):
    """Grupo ideológico do partido (camada 1)."""
    return grupo_da_nota(NOTAS.get(sigla))


def comportamento(pct_governismo, votos):
    """Camada 2: Base do governo, Independente, Oposição ou Dados insuficientes."""
    if pct_governismo is None or votos < MIN_VOTOS_COMPORTAMENTO:
        return SEM_DADOS
    if pct_governismo >= CORTE_BASE:
        return "Base do governo"
    if pct_governismo < CORTE_OPOSICAO:
        return "Oposição"
    return "Independente"
