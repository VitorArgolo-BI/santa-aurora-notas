-- Pergunta: o ateste do Centro Cirúrgico mudou ao longo do ano?
-- Compara os dias de ateste por mês de recebimento da nota. Notas ainda sem ateste ficam fora,
-- por isso novembro e dezembro mostram só as mais rápidas e não servem para comparação.
SELECT
    strftime('%Y-%m', n.data_recebimento)                                          AS mes_recebimento,
    ROUND(AVG(CASE WHEN s.nome_setor =  'Centro Cirúrgico' THEN m.dias_na_etapa END), 1) AS dias_centro_cirurgico,
    ROUND(AVG(CASE WHEN s.nome_setor <> 'Centro Cirúrgico' THEN m.dias_na_etapa END), 1) AS dias_outros_setores,
    SUM(CASE WHEN s.nome_setor = 'Centro Cirúrgico' AND m.data_saida IS NULL THEN 1 ELSE 0 END) AS cc_sem_ateste
FROM movimentacoes AS m
JOIN notas   AS n ON n.id_nota = m.id_nota
JOIN setores AS s ON s.cod_setor = n.cod_setor
WHERE m.etapa = 'Ateste'
GROUP BY mes_recebimento
ORDER BY mes_recebimento;
