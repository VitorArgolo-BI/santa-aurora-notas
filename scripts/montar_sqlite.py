"""
Limpa os dados brutos e monta o banco SQLite usado nas consultas SQL.

As regras são as mesmas aplicadas no Power Query do relatório, para que os
números do SQL e do Power BI possam ser comparados.

Como rodar, depois de gerar_dados.py:
    python scripts/montar_sqlite.py
"""

import sqlite3
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "dados" / "brutos"
DESTINO = RAIZ / "dados" / "santa_aurora.db"


def ler(nome):
    return pd.read_csv(BRUTOS / f"{nome}.csv", sep=";", encoding="utf-8-sig", dtype=str)


def data(serie):
    """Converte datas em aaaa-mm-dd ou dd/mm/aaaa, conforme o formato de cada linha."""
    iso = pd.to_datetime(serie, format="%Y-%m-%d", errors="coerce")
    br = pd.to_datetime(serie, format="%d/%m/%Y", errors="coerce")
    return iso.fillna(br)


def numero(serie):
    return pd.to_numeric(serie.str.replace("R$ ", "", regex=False).str.replace(".", "", regex=False)
                         .str.replace(",", ".", regex=False))


# Notas
n = ler("notas")
n["id_nota"] = n["id_nota"].astype(int)
for col in ["data_emissao", "data_recebimento", "data_vencimento", "data_pagamento"]:
    n[col] = data(n[col])
n["valor_nota"], n["encargos_pagos"] = numero(n["valor_nota"]), numero(n["encargos_pagos"])
# Mesma nota lançada duas vezes: mesmo fornecedor, número, emissão e valor. Fica o primeiro lançamento.
total = len(n)
n = n.sort_values("id_nota").drop_duplicates(["cod_fornecedor", "numero_nf", "data_emissao", "valor_nota"])
print(f"Notas lançadas em duplicidade removidas: {total - len(n)}")

# Movimentações
m = ler("movimentacoes")
total = len(m)
m = m.drop_duplicates()
print(f"Movimentações repetidas removidas: {total - len(m)}")
m["id_mov"], m["id_nota"] = m["id_mov"].astype(int), m["id_nota"].astype(int)
m = m[m["id_nota"].isin(n["id_nota"])].copy()
m["data_entrada"], m["data_saida"] = data(m["data_entrada"]), data(m["data_saida"])
# Entrada depois da saída: as datas foram trocadas. A prova é a etapa seguinte, que começa na maior das duas.
troca = m["data_entrada"] > m["data_saida"]
m.loc[troca, ["data_entrada", "data_saida"]] = m.loc[troca, ["data_saida", "data_entrada"]].to_numpy()
print(f"Movimentações com datas trocadas corrigidas: {troca.sum()}")
m["dias_na_etapa"] = (m["data_saida"] - m["data_entrada"]).dt.days

# Retenções
r = ler("retencoes")
r["id_retencao"], r["id_nota"] = r["id_retencao"].astype(int), r["id_nota"].astype(int)
chave = r["motivo"].str.strip().str.lower()
r["motivo"] = chave.map({
    "sem pedido de compra": "Sem pedido de compra", "sem pedido": "Sem pedido de compra",
    "divergência de valor": "Divergência de valor", "divergencia de valor": "Divergência de valor",
    "divergência de quantidade": "Divergência de quantidade",
    "ateste pendente na área": "Ateste pendente na área", "ateste pendente na area": "Ateste pendente na área",
    "ateste pendente": "Ateste pendente na área",
    "dados fiscais incorretos": "Dados fiscais incorretos",
    "certidão do fornecedor vencida": "Certidão do fornecedor vencida"})
assert r["motivo"].notna().all(), "Há um motivo de retenção sem regra de padronização"
r["data_inicio"], r["data_fim"] = data(r["data_inicio"]), data(r["data_fim"])
r["dias_retida"] = (r["data_fim"] - r["data_inicio"]).dt.days

# Fornecedores e setores
f = ler("fornecedores")
digitos = f["cnpj"].str.replace(r"\D", "", regex=True).str.zfill(14)
f["cnpj"] = (digitos.str[:2] + "." + digitos.str[2:5] + "." + digitos.str[5:8] + "/" + digitos.str[8:12] + "-"
             + digitos.str[12:])
f["prazo_dias"] = f["prazo_dias"].astype(int)
f["multa_atraso_pct"], f["juros_mes_pct"] = numero(f["multa_atraso_pct"]), numero(f["juros_mes_pct"])
s = ler("setores")

# Resumo por nota: a liberação é a saída da última etapa (Financeiro)
liberacao = m[m["etapa"] == "Financeiro"].set_index("id_nota")["data_saida"]
n["data_liberacao"] = n["id_nota"].map(liberacao)
n["dias_liberacao"] = (n["data_liberacao"] - n["data_recebimento"]).dt.days
n["dias_atraso"] = (n["data_pagamento"] - n["data_vencimento"]).dt.days
n["retida"] = n["id_nota"].isin(r["id_nota"]).astype(int)

for df in (n, m, r):
    for col in df.columns[df.columns.str.startswith("data_")]:
        df[col] = df[col].dt.strftime("%Y-%m-%d")
for df, col in ((n, "dias_liberacao"), (n, "dias_atraso"), (m, "dias_na_etapa"), (r, "dias_retida")):
    df[col] = df[col].astype("Int64")

DESTINO.unlink(missing_ok=True)
con = sqlite3.connect(DESTINO)
for nome, df in {"notas": n, "movimentacoes": m, "retencoes": r, "fornecedores": f, "setores": s}.items():
    df.to_sql(nome, con, index=False)
con.commit()
con.close()
print(f"Banco criado em {DESTINO}: {len(n)} notas, {len(m)} movimentações, {len(r)} retenções")
