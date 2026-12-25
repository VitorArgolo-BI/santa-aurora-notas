"""
Calcula em SQL os números que o painel deve mostrar e grava docs/numeros_de_conferencia.md.

Também testa a coerência do banco: as etapas de cada nota precisam se encaixar
e os encargos pagos precisam seguir a regra de multa e juros.

Como rodar, depois de montar_sqlite.py:
    python scripts/conferir_numeros.py
"""

import sqlite3
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
con = sqlite3.connect(RAIZ / "dados" / "santa_aurora.db")

# Cada consulta procura erros e precisa devolver zero
TESTES = {
    "etapa que não começa onde a anterior terminou":
        """SELECT COUNT(*) FROM (SELECT data_entrada, LAG(data_saida) OVER (PARTITION BY id_nota ORDER BY id_mov) AS anterior
           FROM movimentacoes) WHERE anterior IS NOT NULL AND anterior <> data_entrada""",
    "nota liberada cuja soma das etapas difere do prazo total":
        """SELECT COUNT(*) FROM (SELECT n.id_nota FROM notas n JOIN movimentacoes m USING (id_nota)
           WHERE n.data_liberacao IS NOT NULL GROUP BY n.id_nota HAVING SUM(m.dias_na_etapa) <> MAX(n.dias_liberacao))""",
    "nota em aberto sem exatamente uma etapa atual":
        """SELECT COUNT(*) FROM (SELECT n.id_nota FROM notas n LEFT JOIN movimentacoes m
           ON m.id_nota = n.id_nota AND m.data_saida IS NULL
           WHERE n.data_liberacao IS NULL GROUP BY n.id_nota HAVING COUNT(m.id_mov) <> 1)""",
    "encargo diferente de multa mais juros proporcionais":
        """SELECT COUNT(*) FROM notas n JOIN fornecedores f USING (cod_fornecedor) WHERE data_pagamento IS NOT NULL
           AND ABS(encargos_pagos - CASE WHEN dias_atraso > 0
               THEN valor_nota * (multa_atraso_pct + juros_mes_pct / 30 * dias_atraso) ELSE 0 END) > 0.011""",
}
for nome, consulta in TESTES.items():
    erros = con.execute(consulta).fetchone()[0]
    assert erros == 0, f"{erros} casos de {nome}"


def br(valor, casas):
    if valor is None:
        return "-"
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


MEDIDAS = """COUNT(*), SUM(valor_nota), 100.0 * AVG(retida), AVG(dias_liberacao),
    SUM(dias_atraso > 0), 100.0 * SUM(dias_atraso > 0) / COUNT(data_pagamento), SUM(encargos_pagos),
    SUM(data_liberacao IS NULL)"""
COLUNAS = [("Notas Recebidas", 0), ("Valor Recebido (R$)", 0), ("% Retidas", 1), ("Dias Médios de Liberação", 1),
           ("Pagas em Atraso", 0), ("% em Atraso", 1), ("Encargos Pagos (R$)", 0), ("Notas em Aberto", 0)]
texto = ["# Números de conferência", "",
         "Calculados em SQL sobre `dados/santa_aurora.db`. Compare com as medidas do Power BI, usando os mesmos filtros.", ""]
for titulo, rotulo, campo in [("Total de 2025", "Período", "'2025'"), ("Por setor", "Setor", "nome_setor"),
                              ("Por mês de recebimento", "Mês", "strftime('%m/%Y', data_recebimento)")]:
    texto += [f"## {titulo}", "", f"| {rotulo} | " + " | ".join(c for c, _ in COLUNAS) + " |",
              "| --- |" + " ---: |" * len(COLUNAS)]
    for nome, *valores in con.execute(
            f"SELECT {campo}, {MEDIDAS} FROM notas JOIN setores USING (cod_setor) GROUP BY 1 ORDER BY 1"):
        texto.append(f"| {nome} | " + " | ".join(br(v, c) for v, (_, c) in zip(valores, COLUNAS)) + " |")
    texto.append("")

dias = [d for (d,) in con.execute("SELECT dias_liberacao FROM notas WHERE dias_liberacao IS NOT NULL ORDER BY 1")]


def percentil(p):
    """Mesmo cálculo de PERCENTILE.INC: interpola entre as duas posições vizinhas."""
    pos = (len(dias) - 1) * p
    base = int(pos)
    return dias[base] + (pos - base) * (dias[min(base + 1, len(dias) - 1)] - dias[base])


simulado = con.execute((RAIZ / "sql" / "08_simulacao_limite_ateste.sql").read_text(encoding="utf-8")).fetchone()
vencido = con.execute("""SELECT SUM(valor_nota), SUM(CASE WHEN data_vencimento < '2025-12-31' THEN valor_nota END)
                         FROM notas WHERE data_liberacao IS NULL""").fetchone()
texto += ["## Outros indicadores", "", "| Medida | Valor |", "| --- | ---: |",
          f"| Mediana de Dias | {br(percentil(0.5), 1)} |", f"| P90 de Dias | {br(percentil(0.9), 1)} |",
          f"| Valor em Aberto (R$) | {br(vencido[0], 0)} |", f"| Valor Vencido em Aberto (R$) | {br(vencido[1], 0)} |",
          f"| Atrasos Simulados, limite de 7 dias | {br(simulado[2], 0)} |",
          f"| Encargos Simulados, limite de 7 dias (R$) | {br(simulado[4], 0)} |", ""]
con.close()
destino = RAIZ / "docs" / "numeros_de_conferencia.md"
destino.parent.mkdir(exist_ok=True)
destino.write_text("\n".join(texto), encoding="utf-8")
print(f"{len(TESTES)} testes de coerência sem erros. Conferência salva em {destino}")
