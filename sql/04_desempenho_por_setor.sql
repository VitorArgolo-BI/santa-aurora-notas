-- Pergunta: quais setores concentram retenção, falta de pedido e encargos?
SELECT
    s.nome_setor,
    COUNT(*)                                                                      AS notas,
    ROUND(100.0 * AVG(n.retida), 1)                                               AS retidas_pct,
    ROUND(100.0 * SUM(CASE WHEN n.numero_pedido IS NULL THEN 1 ELSE 0 END)
          / COUNT(*), 1)                                                          AS sem_pedido_pct,
    ROUND(AVG(n.dias_liberacao), 1)                                               AS dias_medios_liberacao,
    ROUND(100.0 * SUM(CASE WHEN n.dias_atraso > 0 THEN 1 ELSE 0 END)
          / COUNT(n.data_pagamento), 1)                                           AS atraso_pct,
    ROUND(SUM(n.encargos_pagos), 2)                                               AS encargos_pagos,
    ROUND(100.0 * SUM(n.encargos_pagos) / (SELECT SUM(encargos_pagos) FROM notas), 1) AS encargos_pct
FROM notas AS n
JOIN setores AS s ON s.cod_setor = n.cod_setor
GROUP BY s.nome_setor
ORDER BY encargos_pagos DESC;
