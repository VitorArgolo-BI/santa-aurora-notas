-- Pergunta: os erros fiscais estão espalhados ou vêm de poucos fornecedores?
-- HAVING filtra depois do agrupamento: só fornecedores com 10 ou mais notas com erro.
SELECT
    f.cod_fornecedor,
    f.razao_social,
    COUNT(DISTINCT n.id_nota)                          AS notas,
    COUNT(r.id_retencao)                               AS notas_com_erro,
    ROUND(100.0 * COUNT(r.id_retencao) / COUNT(DISTINCT n.id_nota), 1) AS erro_pct,
    ROUND(100.0 * COUNT(r.id_retencao)
          / (SELECT COUNT(*) FROM retencoes WHERE motivo = 'Dados fiscais incorretos'), 1) AS peso_no_total_pct
FROM notas AS n
JOIN fornecedores AS f ON f.cod_fornecedor = n.cod_fornecedor
LEFT JOIN retencoes AS r
       ON r.id_nota = n.id_nota
      AND r.motivo = 'Dados fiscais incorretos'
GROUP BY f.cod_fornecedor, f.razao_social
HAVING COUNT(r.id_retencao) >= 10
ORDER BY notas_com_erro DESC;
