-- Pergunta: quanto se economizaria com um limite de 7 dias corridos para o ateste?
-- Cada dia de ateste acima do limite é descontado do atraso da nota, e os encargos são recalculados.
WITH simulacao AS (
    SELECT
        n.valor_nota,
        n.encargos_pagos,
        n.dias_atraso,
        MAX(n.dias_atraso, 0)                                       AS atraso_real,
        MAX(n.dias_atraso - MAX(m.dias_na_etapa - 7, 0), 0)         AS atraso_simulado,
        f.multa_atraso_pct,
        f.juros_mes_pct
    FROM notas AS n
    JOIN movimentacoes AS m ON m.id_nota = n.id_nota AND m.etapa = 'Ateste'
    JOIN fornecedores  AS f ON f.cod_fornecedor = n.cod_fornecedor
    WHERE n.data_pagamento IS NOT NULL
)
SELECT
    COUNT(*)                                                 AS notas_pagas,
    SUM(CASE WHEN atraso_real     > 0 THEN 1 ELSE 0 END)     AS em_atraso_hoje,
    SUM(CASE WHEN atraso_simulado > 0 THEN 1 ELSE 0 END)     AS em_atraso_simulado,
    ROUND(SUM(encargos_pagos), 2)                            AS encargos_hoje,
    ROUND(SUM(CASE WHEN atraso_simulado > 0
              THEN valor_nota * (multa_atraso_pct + juros_mes_pct / 30 * atraso_simulado)
              ELSE 0 END), 2)                                AS encargos_simulados
FROM simulacao;
