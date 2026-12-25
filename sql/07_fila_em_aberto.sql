-- Pergunta: o que estava parado em 31/12/2025, e em qual etapa?
-- Cada nota em aberto tem uma única movimentação sem data de saída: a etapa onde ela está.
SELECT
    m.etapa                                                                       AS etapa_atual,
    COUNT(*)                                                                      AS notas,
    ROUND(SUM(n.valor_nota), 2)                                                   AS valor,
    ROUND(AVG(julianday('2025-12-31') - julianday(n.data_recebimento)), 1)        AS idade_media_dias,
    SUM(CASE WHEN n.data_vencimento < '2025-12-31' THEN 1 ELSE 0 END)             AS notas_vencidas,
    ROUND(SUM(CASE WHEN n.data_vencimento < '2025-12-31' THEN n.valor_nota ELSE 0 END), 2) AS valor_vencido
FROM notas AS n
JOIN movimentacoes AS m ON m.id_nota = n.id_nota AND m.data_saida IS NULL
WHERE n.data_liberacao IS NULL
GROUP BY m.etapa
ORDER BY valor DESC;
