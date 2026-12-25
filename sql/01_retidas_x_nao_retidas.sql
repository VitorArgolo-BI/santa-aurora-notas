-- Pergunta: quanto custa reter uma nota?
-- Compara notas retidas e não retidas em prazo, atraso no pagamento e encargos (multa e juros).
SELECT
    CASE WHEN retida = 1 THEN 'Retida' ELSE 'Não retida' END        AS situacao,
    COUNT(*)                                                        AS notas,
    ROUND(AVG(dias_liberacao), 1)                                   AS dias_medios_liberacao,
    COUNT(data_pagamento)                                           AS notas_pagas,
    SUM(CASE WHEN dias_atraso > 0 THEN 1 ELSE 0 END)                AS pagas_em_atraso,
    ROUND(100.0 * SUM(CASE WHEN dias_atraso > 0 THEN 1 ELSE 0 END)
          / COUNT(data_pagamento), 1)                               AS atraso_pct,
    ROUND(SUM(encargos_pagos), 2)                                   AS encargos_pagos
FROM notas
GROUP BY retida
ORDER BY retida DESC;
