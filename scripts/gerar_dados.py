"""
Gera a base fictícia do projeto: notas fiscais de fornecedores do Hospital Santa Aurora.

Cria 5 arquivos CSV (separador ";" e decimal ",", padrão brasileiro) em
dados/brutos: notas.csv, movimentacoes.csv, retencoes.csv, fornecedores.csv
e setores.csv.

Cada nota passa por 5 etapas, em dias úteis: Recebimento, Conferência, Ateste,
Fiscal e Financeiro. A base é uma fotografia de 31/12/2025: o que aconteceria
depois dessa data ainda não existe, então as últimas notas estão em aberto.
A exportação traz também os problemas de qualidade tratados na limpeza.

Como rodar, dentro da pasta do projeto:
    pip install -r requirements.txt
    python scripts/gerar_dados.py

A semente aleatória é fixa (SEED), então o resultado é sempre o mesmo.
"""

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2025
rng = np.random.default_rng(SEED)
FOTO = np.datetime64("2025-12-31")
N_NOTAS = 5400

PASTA_SAIDA = Path(__file__).resolve().parent.parent / "dados" / "brutos"
PASTA_SAIDA.mkdir(parents=True, exist_ok=True)

# Feriados de 2025 em dia útil (nacionais, Carnaval, Corpus Christi e aniversário de Anápolis) e início de 2026
FERIADOS = np.array(
    ["2025-01-01", "2025-03-03", "2025-03-04", "2025-04-18", "2025-04-21", "2025-05-01", "2025-06-19",
     "2025-07-31", "2025-11-20", "2025-12-25", "2026-01-01"], dtype="datetime64[D]")


def somar_uteis(data, dias):
    """Soma dias úteis a uma data. Com 0 dias, devolve a própria data (ou o próximo dia útil)."""
    return np.busday_offset(data, dias, roll="forward", holidays=FERIADOS)


def cnpj_valido(base12: str) -> str:
    """Calcula os 2 dígitos verificadores e devolve o CNPJ formatado."""

    def digito(numeros, pesos):
        resto = sum(int(n) * p for n, p in zip(numeros, pesos)) % 11
        return "0" if resto < 2 else str(11 - resto)

    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    p2 = [6] + p1
    d1 = digito(base12, p1)
    d2 = digito(base12 + d1, p2)
    s = base12 + d1 + d2
    return f"{s[:2]}.{s[2:5]}.{s[5:8]}/{s[8:12]}-{s[12:]}"


# ---------------------------------------------------------------------------
# Setores: quem pede a compra e depois atesta que recebeu
# ---------------------------------------------------------------------------
# código, setor, categoria comprada, participação nas notas, valor típico (R$),
# média de dias úteis no ateste, chance de nota sem pedido de compra
SETORES = [
    ("S01", "Farmácia", "Medicamentos", 0.24, 7200, 3.0, 0.03),
    ("S02", "Almoxarifado Central", "Material hospitalar", 0.19, 4300, 2.8, 0.03),
    ("S03", "Centro Cirúrgico", "Órteses e próteses", 0.14, 9800, 8.2, 0.20),
    ("S04", "Manutenção Predial", "Manutenção", 0.11, 2600, 7.6, 0.38),
    ("S05", "Nutrição", "Alimentação", 0.10, 2100, 3.2, 0.04),
    ("S06", "Laboratório", "Reagentes e análises", 0.08, 4100, 3.4, 0.04),
    ("S07", "UTI", "Gases e equipamentos", 0.05, 6300, 3.8, 0.06),
    ("S08", "Diagnóstico por Imagem", "Contraste e filmes", 0.04, 5600, 3.6, 0.05),
    ("S09", "Higienização e Lavanderia", "Limpeza", 0.03, 3400, 3.2, 0.05),
    ("S10", "Tecnologia da Informação", "Tecnologia", 0.02, 3900, 4.0, 0.08),
]
setores = pd.DataFrame(
    [(c, n, f"CC-{100 + 10 * i}", "Assistencial" if c in ("S01", "S03", "S06", "S07", "S08") else "Apoio")
     for i, (c, n, *_) in enumerate(SETORES, 1)],
    columns=["cod_setor", "nome_setor", "centro_custo", "tipo_setor"])

# ---------------------------------------------------------------------------
# Fornecedores
# ---------------------------------------------------------------------------
PREFIXOS = ["Vale Claro", "Serra Dourada Sul", "Ipê Branco", "Rio Manso", "Buriti Alto", "Campo Sereno", "Pedra Lisa",
            "Lagoa Mansa", "Pequi Verde", "Morro Azul"]
RAMOS = {
    "Medicamentos": "Distribuidora de Medicamentos", "Material hospitalar": "Produtos Hospitalares",
    "Órteses e próteses": "Implantes", "Manutenção": "Engenharia e Manutenção", "Alimentação": "Alimentos",
    "Reagentes e análises": "Diagnóstica", "Gases e equipamentos": "Gases e Equipamentos",
    "Contraste e filmes": "Imagem Médica", "Limpeza": "Higiene Profissional", "Tecnologia": "Sistemas",
}
QTD_FORNECEDORES = [10, 9, 8, 9, 7, 6, 4, 4, 4, 3]
CIDADES = [("Anápolis", "GO"), ("Goiânia", "GO"), ("Aparecida de Goiânia", "GO"), ("Brasília", "DF"),
           ("Uberlândia", "MG"), ("Ribeirão Preto", "SP")]
linhas = []
for (_, _, categoria, *_), qtd in zip(SETORES, QTD_FORNECEDORES):
    for prefixo in rng.permutation(PREFIXOS)[:qtd]:
        cidade, uf = CIDADES[rng.choice(6, p=[0.30, 0.34, 0.12, 0.10, 0.07, 0.07])]
        linhas.append({
            "cod_fornecedor": f"F{len(linhas) + 1:03d}",
            "razao_social": f"{prefixo} {RAMOS[categoria]} Ltda",
            "cnpj": cnpj_valido(f"{rng.integers(10_000_000, 59_999_999)}0001"),
            "categoria": categoria, "cidade": cidade, "uf": uf,
            "prazo_dias": int(rng.choice([21, 28, 30], p=[0.30, 0.45, 0.25])),
            "multa_atraso_pct": 0.02, "juros_mes_pct": 0.01,
        })
fornecedores = pd.DataFrame(linhas)
# Poucos fornecedores concentram os erros fiscais
erro_fiscal = dict.fromkeys(fornecedores["cod_fornecedor"], 0.025)
for cod in rng.choice(fornecedores.query("categoria in ['Medicamentos', 'Material hospitalar', 'Alimentação']")
                      ["cod_fornecedor"], 5, replace=False):
    erro_fiscal[cod] = 0.24

# ---------------------------------------------------------------------------
# Notas, movimentações e retenções
# ---------------------------------------------------------------------------
dias_2025 = np.arange("2025-01-02", "2026-01-01", dtype="datetime64[D]")
uteis = dias_2025[np.is_busday(dias_2025, holidays=FERIADOS)]
recebimentos = np.sort(rng.choice(uteis, N_NOTAS))
indice_setor = rng.choice(len(SETORES), N_NOTAS, p=[s[3] for s in SETORES])
por_categoria = {c: g.to_dict("records") for c, g in fornecedores.groupby("categoria")}

notas, movs, rets = [], [], []


def curta(media):
    """Duração de uma etapa em dias úteis: quase sempre curta, às vezes longa."""
    return int(np.floor(rng.gamma(1.6, media / 1.6) + 0.35))


for i, (receb, k) in enumerate(zip(recebimentos, indice_setor), 1):
    cod_setor, _, categoria, _, valor_tipico, media_ateste, chance_sem_pedido = SETORES[k]
    forn = por_categoria[categoria][rng.integers(len(por_categoria[categoria]))]
    emissao = receb - np.timedelta64(int(rng.choice([1, 2, 3, 4, 5, 6], p=[.18, .27, .22, .15, .10, .08])), "D")
    vencimento = somar_uteis(emissao + np.timedelta64(forn["prazo_dias"], "D"), 0)
    valor = round(float(np.clip(rng.lognormal(np.log(valor_tipico), 0.75), 120, 180_000)), 2)
    sem_pedido = rng.random() < chance_sem_pedido
    # A partir de setembro, o ateste do Centro Cirúrgico fica mais lento
    if cod_setor == "S03" and receb >= np.datetime64("2025-09-01"):
        media_ateste *= 1.6

    # Retenções possíveis: (etapa, motivo, dias úteis parados)
    paradas = {}
    if sem_pedido:
        paradas["Conferência"] = ("Sem pedido de compra", 4 + curta(6.5))
        media_ateste *= 1.35
    elif (sorteio := rng.random()) < 0.05:
        paradas["Conferência"] = ("Divergência de valor", 1 + curta(4.0))
    elif sorteio < 0.075:
        paradas["Conferência"] = ("Divergência de quantidade", 1 + curta(3.0))
    if (sorteio := rng.random()) < erro_fiscal[forn["cod_fornecedor"]]:
        paradas["Fiscal"] = ("Dados fiscais incorretos", 2 + curta(4.0))
    elif sorteio > 0.985:
        paradas["Fiscal"] = ("Certidão do fornecedor vencida", 2 + curta(5.0))

    duracao = {"Recebimento": curta(0.7), "Conferência": curta(1.2), "Ateste": 1 + curta(media_ateste - 1),
               "Fiscal": curta(1.2), "Financeiro": curta(1.1)}
    # Ateste acima de 7 dias úteis é registrado como retenção pela área de contas a pagar
    if duracao["Ateste"] > 7:
        paradas["Ateste"] = ("Ateste pendente na área", duracao["Ateste"] - 7)

    entrada = receb
    for etapa, dias in duracao.items():
        if entrada > FOTO:
            break
        parada = paradas.get(etapa)
        if etapa == "Ateste" and parada:
            inicio = somar_uteis(entrada, 7)
            saida = somar_uteis(entrada, dias)
        else:
            inicio = entrada
            saida = somar_uteis(entrada, dias + (parada[1] if parada else 0))
        if parada and inicio <= FOTO:
            fim = saida if etapa == "Ateste" else somar_uteis(entrada, parada[1])
            rets.append((i, etapa, parada[0], inicio, fim if fim <= FOTO else None))
        movs.append((i, etapa, entrada, saida if saida <= FOTO else None))
        entrada = saida
    # Liberada antes do vencimento: paga no vencimento. Depois disso: paga no dia útil seguinte à liberação
    pagamento = vencimento if entrada < vencimento else somar_uteis(entrada, 1)
    atraso = int((pagamento - vencimento).astype(int))
    encargos = round(valor * (0.02 + 0.01 / 30 * atraso), 2) if atraso > 0 else 0.0
    paga = pagamento <= FOTO
    notas.append((i, int(rng.integers(1_000, 99_999)), forn["cod_fornecedor"], cod_setor,
                  None if sem_pedido else f"PC{250000 + i}", emissao, receb, vencimento, valor,
                  pagamento if paga else None, encargos if paga else None))

notas = pd.DataFrame(notas, columns=["id_nota", "numero_nf", "cod_fornecedor", "cod_setor", "numero_pedido", "data_emissao",
                                     "data_recebimento", "data_vencimento", "valor_nota", "data_pagamento", "encargos_pagos"])
movs = pd.DataFrame(movs, columns=["id_nota", "etapa", "data_entrada", "data_saida"])
rets = pd.DataFrame(rets, columns=["id_nota", "etapa", "motivo", "data_inicio", "data_fim"])

# ---------------------------------------------------------------------------
# Problemas de qualidade, como em uma exportação real
# ---------------------------------------------------------------------------
# 1. A mesma nota lançada duas vezes no protocolo, com outro id e parada no Recebimento
repetidas = notas[notas["data_recebimento"] < "2025-11-01"].sample(23, random_state=SEED).sort_values("id_nota").copy()
repetidas["id_nota"] = range(N_NOTAS + 1, N_NOTAS + 24)
repetidas["data_recebimento"] = somar_uteis(repetidas["data_recebimento"].to_numpy().astype("datetime64[D]"), 2)
repetidas[["data_pagamento", "encargos_pagos"]] = None
notas = pd.concat([notas, repetidas], ignore_index=True)
movs = pd.concat([movs, pd.DataFrame({"id_nota": repetidas["id_nota"], "etapa": "Recebimento",
                                      "data_entrada": repetidas["data_recebimento"], "data_saida": None})], ignore_index=True)
movs.insert(0, "id_mov", range(1, len(movs) + 1))
rets.insert(0, "id_retencao", range(1, len(rets) + 1))
for df in (notas, movs, rets):
    for col in df.columns[df.columns.str.startswith("data_")]:
        df[col] = pd.to_datetime(df[col])

# 2. Entrada e saída trocadas em 31 movimentações do Ateste
trocar = movs[(movs["etapa"] == "Ateste") & movs["data_saida"].notna() & (movs["data_saida"] > movs["data_entrada"])
              ].sample(31, random_state=SEED).index
movs.loc[trocar, ["data_entrada", "data_saida"]] = movs.loc[trocar, ["data_saida", "data_entrada"]].to_numpy()


def texto_data(serie, fracao_br):
    """Grava datas como texto, uma parte em dd/mm/aaaa e o resto em aaaa-mm-dd."""
    br = rng.random(len(serie)) < fracao_br
    return pd.Series(np.where(br, serie.dt.strftime("%d/%m/%Y"), serie.dt.strftime("%Y-%m-%d")), index=serie.index
                     ).where(serie.notna(), "")


def numero_br(serie):
    return serie.map(lambda x: "" if pd.isna(x) else f"{x:.2f}".replace(".", ","))


# 3. Datas em dois formatos
for df, fracao in ((notas, 0.0), (movs, 0.12), (rets, 0.0)):
    for col in df.columns[df.columns.str.startswith("data_")]:
        df[col] = texto_data(df[col], fracao)
# 4. Alguns valores gravados como texto, com R$ e ponto de milhar
valor = notas["valor_nota"]
notas["valor_nota"] = numero_br(valor)
alvo = rng.random(len(notas)) < 0.04
notas.loc[alvo, "valor_nota"] = valor[alvo].map(lambda x: "R$ " + f"{x:,.2f}".translate(str.maketrans(",.", ".,")))
notas["encargos_pagos"] = numero_br(notas["encargos_pagos"].astype(float))
# 5. Motivo de retenção digitado de jeitos diferentes
variantes = {"Sem pedido de compra": ["SEM PEDIDO DE COMPRA", "Sem pedido", "sem pedido de compra "],
             "Divergência de valor": ["Divergencia de valor", "DIVERGÊNCIA DE VALOR"],
             "Ateste pendente na área": ["ATESTE PENDENTE", "Ateste pendente na area"],
             "Dados fiscais incorretos": ["Dados fiscais incorretos ", "DADOS FISCAIS INCORRETOS"]}
for motivo, opcoes in variantes.items():
    alvo = rets.index[(rets["motivo"] == motivo) & (rng.random(len(rets)) < 0.18)]
    rets.loc[alvo, "motivo"] = rng.choice(opcoes, len(alvo))
# 6. Linhas repetidas por completo na exportação das movimentações
movs = pd.concat([movs, movs.sample(260, random_state=SEED)]).sort_values("id_mov", kind="stable")
# 7. CNPJ sem pontuação e sem os zeros à esquerda
alvo = rng.random(len(fornecedores)) < 0.15
fornecedores.loc[alvo, "cnpj"] = fornecedores.loc[alvo, "cnpj"].str.replace(r"\D", "", regex=True).str.lstrip("0")

for nome, df in {"notas": notas, "movimentacoes": movs, "retencoes": rets, "fornecedores": fornecedores,
                 "setores": setores}.items():
    df.to_csv(PASTA_SAIDA / f"{nome}.csv", sep=";", decimal=",", index=False, encoding="utf-8-sig")
    print(f"{nome}.csv: {len(df)} linhas")
