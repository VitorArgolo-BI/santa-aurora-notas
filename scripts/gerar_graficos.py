"""
Gera os gráficos do README (pasta imagens/) a partir do banco SQLite.

Como rodar, depois de montar_sqlite.py:
    python scripts/gerar_graficos.py
"""

import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
IMAGENS = RAIZ / "imagens"
IMAGENS.mkdir(exist_ok=True)
AZUL, LARANJA, CINZA, TEXTO, APOIO = "#257DE0", "#D1521A", "#A3A3A3", "#191919", "#5F5F5F"
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out"]

plt.rcParams.update({
    "font.size": 11, "text.color": TEXTO, "axes.labelcolor": APOIO, "xtick.color": APOIO, "ytick.color": APOIO,
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#CFCFCF",
    "axes.grid": True, "grid.color": "#ECECEC", "axes.axisbelow": True,
})


def br(valor, casas=1):
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def salvar(fig, titulo, nome):
    fig.suptitle(titulo, x=0.02, ha="left", fontsize=14, fontweight="bold")
    fig.savefig(IMAGENS / nome, dpi=150)
    plt.close(fig)


def barras(dados, destaque, rotulo, eixo, titulo, nome):
    """Barras horizontais em ordem, com as conclusões em destaque."""
    dados = dados.sort_values()
    fig, ax = plt.subplots(figsize=(9, 4.3), layout="constrained")
    desenho = ax.barh(dados.index, dados, color=[LARANJA if x in destaque else CINZA for x in dados.index], height=0.62)
    ax.bar_label(desenho, [rotulo(x) for x in dados], padding=4)
    ax.set_xlim(0, dados.max() * 1.15)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel(eixo)
    salvar(fig, titulo, nome)


def consulta(nome):
    return pd.read_sql((RAIZ / "sql" / nome).read_text(encoding="utf-8"), con)


con = sqlite3.connect(RAIZ / "dados" / "santa_aurora.db")

etapas = consulta("02_tempo_por_etapa.sql").set_index("etapa")["tempo_total_pct"]
barras(etapas, ["Ateste"], lambda x: br(x) + "%", "Parte do tempo total de liberação",
       "O ateste consome quase metade do tempo; o Financeiro, menos de 10%", "01-tempo-por-etapa.png")

motivos = consulta("03_motivos_de_retencao.sql").set_index("motivo")["dias_parados"]
barras(motivos, ["Sem pedido de compra", "Ateste pendente na área"], lambda x: br(x, 0), "Dias parados em 2025, somando todas as notas",
       "Falta de pedido e ateste pendente somam 73% dos dias parados", "02-motivos-de-retencao.png")

setores = consulta("04_desempenho_por_setor.sql").set_index("nome_setor")["encargos_pagos"] / 1000
barras(setores, ["Centro Cirúrgico", "Manutenção Predial"], br, "Multa e juros pagos em 2025 (R$ mil)",
       "Dois setores geram 77% dos encargos", "03-encargos-por-setor.png")

# Novembro e dezembro ficam fora: parte das notas ainda não tinha ateste em 31/12
m = consulta("05_ateste_centro_cirurgico.sql").iloc[:10]
fig, ax = plt.subplots(figsize=(9, 4.3), layout="constrained")
for coluna, cor, nome in [("dias_centro_cirurgico", LARANJA, "Centro\nCirúrgico"), ("dias_outros_setores", CINZA, "Outros\nsetores")]:
    ax.plot(MESES, m[coluna], color=cor, lw=2, marker="o", ms=6)
    ax.annotate(f"{nome}\n{br(m[coluna].iloc[-1])}", (9, m[coluna].iloc[-1]), xytext=(12, 0), textcoords="offset points", va="center")
ax.set_ylim(0, 25)
ax.set_xlim(-0.3, 10.2)
ax.set_ylabel("Dias médios de ateste")
ax.set_xlabel("Mês de recebimento da nota, 2025")
salvar(fig, "O ateste do Centro Cirúrgico piorou a partir de setembro", "04-ateste-centro-cirurgico.png")
con.close()
print(f"Gráficos salvos em {IMAGENS}")
