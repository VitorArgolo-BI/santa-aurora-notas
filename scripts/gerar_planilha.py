"""
Monta excel/simulador_liberacao.xlsx: tempo por setor e etapa e simulador de encargos.

Os dados por nota vêm do banco; médias, percentuais e simulação são fórmulas,
para que a lógica possa ser conferida célula a célula.

Como rodar, depois de montar_sqlite.py:
    python scripts/gerar_planilha.py
"""

import sqlite3
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill

RAIZ = Path(__file__).resolve().parent.parent
ETAPAS = ["Recebimento", "Conferência", "Ateste", "Fiscal", "Financeiro"]

with sqlite3.connect(RAIZ / "dados" / "santa_aurora.db") as con:
    df = pd.read_sql(
        """SELECT n.id_nota, s.nome_setor, f.razao_social, n.valor_nota,
                  SUM(CASE WHEN m.etapa = 'Recebimento' THEN m.dias_na_etapa END) AS d1,
                  SUM(CASE WHEN m.etapa = 'Conferência' THEN m.dias_na_etapa END) AS d2,
                  SUM(CASE WHEN m.etapa = 'Ateste'      THEN m.dias_na_etapa END) AS d3,
                  SUM(CASE WHEN m.etapa = 'Fiscal'      THEN m.dias_na_etapa END) AS d4,
                  SUM(CASE WHEN m.etapa = 'Financeiro'  THEN m.dias_na_etapa END) AS d5,
                  (SELECT COALESCE(SUM(r.dias_retida), 0) FROM retencoes r
                    WHERE r.id_nota = n.id_nota AND r.motivo = 'Sem pedido de compra') AS dias_sem_pedido,
                  n.dias_atraso, n.encargos_pagos
           FROM notas n
           JOIN setores s USING (cod_setor)
           JOIN fornecedores f USING (cod_fornecedor)
           JOIN movimentacoes m ON m.id_nota = n.id_nota
           WHERE n.data_pagamento IS NOT NULL
           GROUP BY n.id_nota ORDER BY n.id_nota""", con)

AZUL, CLARO = PatternFill("solid", fgColor="1F4E79"), PatternFill("solid", fgColor="DCEBFB")
MOEDA, PCT, DIAS = '"R$" #,##0', "0.0%", "0.0"
NEGRITO = Font(name="Calibri", bold=True)


def cabecalho(aba, linha, titulos):
    for col, titulo in enumerate(titulos, 1):
        celula = aba.cell(linha, col, titulo)
        celula.font, celula.fill = Font(name="Calibri", bold=True, color="FFFFFF"), AZUL
        celula.alignment = Alignment(wrap_text=True, vertical="center")


wb = Workbook()
sim, tempo, notas = wb.active, wb.create_sheet("Tempo por etapa"), wb.create_sheet("Notas")
sim.title = "Simulador"
n = len(df) + 1

# Uma nota paga por linha
cabecalho(notas, 1, ["Nota", "Setor", "Fornecedor", "Valor", *ETAPAS, "Dias parada sem pedido", "Atraso (dias)", "Encargos pagos",
                     "Dias economizados", "Atraso simulado", "Encargos simulados"])
for i, linha in enumerate(df.itertuples(index=False), 2):
    notas.append([
        *linha,
        f'=MAX(0,G{i}-Simulador!$B$5)+IF(Simulador!$B$6="Sim",J{i},0)',
        f"=MAX(0,K{i}-M{i})",
        f"=IF(N{i}>0,D{i}*(Simulador!$B$7+Simulador!$B$8/30*N{i}),0)",
    ])
    for col in "DLO":
        notas[f"{col}{i}"].number_format = '"R$" #,##0.00'
for col, largura in zip("ABCDEFGHIJKLMNO", [8, 25, 46, 14, 13, 12, 9, 9, 11, 13, 10, 13, 13, 11, 13]):
    notas.column_dimensions[col].width = largura
notas.row_dimensions[1].height = 32
notas.freeze_panes = "D2"
notas.auto_filter.ref = f"A1:O{n}"

# Simulador com parâmetros editáveis
sim["A1"] = "Simulador de liberação de notas: Hospital Santa Aurora"
sim["A1"].font = Font(name="Calibri", bold=True, size=14)
sim["A2"] = "Empresa e dados fictícios. Altere as células azuis e os resultados são recalculados."
cabecalho(sim, 4, ["Parâmetro", "Valor", "Explicação"])
for linha, (nome, valor, texto, formato) in enumerate([
    ("Limite para o ateste (dias corridos)", 7, "7 dias corridos equivalem a 5 dias úteis. Use 999 para ver a situação atual.", "0"),
    ("Eliminar parada por falta de pedido?", "Não", "Escreva Sim para supor que toda nota chega com pedido de compra.", "@"),
    ("Multa por atraso", 0.02, "Cobrada uma vez sobre o valor da nota.", PCT),
    ("Juros por mês", 0.01, "Proporcionais aos dias de atraso.", PCT)], 5):
    sim.cell(linha, 1, nome)
    sim.cell(linha, 3, texto)
    celula = sim.cell(linha, 2, valor)
    celula.number_format, celula.fill, celula.alignment = formato, CLARO, Alignment(horizontal="right")

cabecalho(sim, 11, ["Resultado", "Atual", "Simulado", "Diferença"])
for linha, (nome, atual, novo, formato) in enumerate([
    ("Notas pagas", f"=COUNT(Notas!A2:A{n})", f"=COUNT(Notas!A2:A{n})", "#,##0"),
    ("Pagas em atraso", f'=COUNTIF(Notas!K2:K{n},">0")', f'=COUNTIF(Notas!N2:N{n},">0")', "#,##0"),
    ("% em atraso", "=B13/B12", "=C13/C12", PCT),
    ("Encargos (multa e juros)", f"=SUM(Notas!L2:L{n})", f"=SUM(Notas!O2:O{n})", MOEDA)], 12):
    for col, valor in enumerate([nome, atual, novo, f"=C{linha}-B{linha}"], 1):
        sim.cell(linha, col, valor).number_format = formato if col > 1 else "@"
sim["A17"] = ("A simulação desconta do atraso cada dia economizado e mantém o tempo das outras etapas. "
              "É uma estimativa, não uma promessa de resultado.")

cabecalho(sim, 19, ["Setor", "Encargos atuais", "Encargos simulados", "Diferença"])
lista = df.groupby("nome_setor")["encargos_pagos"].sum().sort_values(ascending=False).index
for linha, setor in enumerate(lista, 20):
    sim.append([setor, f"=SUMIF(Notas!$B$2:$B${n},A{linha},Notas!$L$2:$L${n})",
                f"=SUMIF(Notas!$B$2:$B${n},A{linha},Notas!$O$2:$O${n})", f"=C{linha}-B{linha}"])
fim = 19 + len(lista)
sim.append(["Total", *(f"=SUM({c}20:{c}{fim})" for c in "BCD")])
for linha in range(20, fim + 2):
    for col in "BCD":
        sim[f"{col}{linha}"].number_format = MOEDA
for col in "ABCD":
    sim[f"{col}{fim + 1}"].font = NEGRITO
for col, largura in zip("ABCD", [38, 18, 20, 16]):
    sim.column_dimensions[col].width = largura

# Tempo médio por setor e etapa
tempo["A1"] = "Dias corridos em cada etapa, em média (notas pagas)"
tempo["A1"].font = Font(name="Calibri", bold=True, size=14)
cabecalho(tempo, 3, ["Setor", *ETAPAS, "Total", "% do tempo no ateste"])
setores = [*df.groupby("nome_setor")["d3"].mean().sort_values(ascending=False).index, "Todos"]
for linha, setor in enumerate(setores, 4):
    tempo.cell(linha, 1, setor)
    for col, letra in enumerate("EFGHI", 2):
        formula = (f"=AVERAGE(Notas!{letra}$2:{letra}${n})" if setor == "Todos"
                   else f"=AVERAGEIFS(Notas!{letra}$2:{letra}${n},Notas!$B$2:$B${n},$A{linha})")
        tempo.cell(linha, col, formula).number_format = DIAS
    tempo.cell(linha, 7, f"=SUM(B{linha}:F{linha})").number_format = DIAS
    tempo.cell(linha, 8, f"=D{linha}/G{linha}").number_format = PCT
for col in "ABCDEFGH":
    tempo[f"{col}{3 + len(setores)}"].font = NEGRITO
    tempo.column_dimensions[col].width = 28 if col == "A" else 13
tempo.row_dimensions[3].height = 32
tempo.conditional_formatting.add(f"B4:F{2 + len(setores)}",
                                 ColorScaleRule(start_type="min", start_color="FFFFFF", end_type="max", end_color="F47230"))

destino = RAIZ / "excel" / "simulador_liberacao.xlsx"
destino.parent.mkdir(exist_ok=True)
wb.save(destino)
print(f"Planilha criada em {destino}")
