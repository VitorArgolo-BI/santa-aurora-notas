"""
Gera os gráficos do README (pasta imagens/) a partir do banco SQLite.

Como rodar, depois de montar_sqlite.py:
    python scripts/gerar_graficos.py
"""

import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import pandas as pd

from identidade import AZUL, IMAGENS, ROSA, br, quadro, salvar

RAIZ = Path(__file__).resolve().parent.parent
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out"]


def barras(dados, destaque, rotulo, subtitulo, titulo, nome):
    """Barras horizontais em ordem, com as conclusões em destaque."""
    dados = dados.sort_values()
    fig, ax = quadro(titulo, subtitulo)
    desenho = ax.barh(dados.index, dados, color=[ROSA if x in destaque else AZUL for x in dados.index], height=0.62)
    ax.bar_label(desenho, [rotulo(x) for x in dados], padding=4)
    ax.set_xlim(0, dados.max() * 1.15)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(lambda x, _: br(x, 0))
    salvar(fig, nome)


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
fig, ax = quadro("O ateste do Centro Cirúrgico piorou a partir de setembro",
                 "Dias médios de ateste, por mês de recebimento da nota, 2025")
for coluna, cor, nome in [("dias_centro_cirurgico", ROSA, "Centro\nCirúrgico"), ("dias_outros_setores", AZUL, "Outros\nsetores")]:
    ax.plot(MESES, m[coluna], color=cor, lw=2, marker="o", ms=6)
    ax.annotate(f"{nome}\n{br(m[coluna].iloc[-1])}", (9, m[coluna].iloc[-1]), xytext=(12, 0), textcoords="offset points", va="center")
ax.set_ylim(0, 25)
ax.set_xlim(-0.3, 10.2)
salvar(fig, "04-ateste-centro-cirurgico.png")
con.close()
print(f"Gráficos salvos em {IMAGENS}")
