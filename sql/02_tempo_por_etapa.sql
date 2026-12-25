-- Pergunta: em qual etapa a nota passa mais tempo?
-- Considera só notas já liberadas, para que todas tenham as 5 etapas completas.
SELECT
    m.etapa,
    COUNT(*)                                    AS notas,
    ROUND(AVG(m.dias_na_etapa), 1)              AS dias_medios,
    MAX(m.dias_na_etapa)                        AS maior_tempo,
    ROUND(100.0 * SUM(m.dias_na_etapa)
          / (SELECT SUM(dias_liberacao) FROM notas), 1) AS tempo_total_pct
FROM movimentacoes AS m
JOIN notas AS n ON n.id_nota = m.id_nota
WHERE n.data_liberacao IS NOT NULL
GROUP BY m.etapa
ORDER BY dias_medios DESC;
