-- Pergunta: por que as notas ficam retidas?
-- Ordena pelo total de dias parados, que junta frequência e duração.
SELECT
    motivo,
    COUNT(*)                                                              AS retencoes,
    ROUND(AVG(dias_retida), 1)                                            AS dias_medios,
    SUM(dias_retida)                                                      AS dias_parados,
    ROUND(100.0 * SUM(dias_retida) / (SELECT SUM(dias_retida) FROM retencoes), 1) AS dias_parados_pct
FROM retencoes
GROUP BY motivo
ORDER BY dias_parados DESC;
