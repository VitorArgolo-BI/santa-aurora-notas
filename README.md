# Notas fiscais retidas e tempo de liberação em um hospital

**Quase um terço das notas de fornecedores ficou retido em 2025, e elas geraram 99% da multa e dos juros pagos. O atraso não nasce no Financeiro: quase metade do tempo se perde no ateste.**

Análise de 5.400 notas fiscais do Hospital Santa Aurora, um hospital fictício de 180 leitos em Anápolis (GO). Empresa, fornecedores e dados são fictícios.

![Prévia da página Visão geral do painel](imagens/painel-1-visao-geral.png)

## O problema

Fornecedores reclamavam de pagamentos atrasados, e a cobrança caía sobre o Financeiro. As perguntas foram:

1. Quanto custa reter uma nota?
2. Em qual etapa a nota passa mais tempo?
3. Por que as notas ficam retidas?
4. Quais setores e fornecedores concentram o problema?
5. Quanto se economizaria com um prazo máximo para o ateste?

Cada nota passa por 5 etapas: Recebimento, Conferência, Ateste, Fiscal e Financeiro. **Ateste** é a confirmação, pelo setor que pediu a compra, de que o produto ou serviço foi entregue.

## O que os dados mostram

| Indicador de 2025 | Notas retidas | Não retidas |
| --- | ---: | ---: |
| Notas | 1.667 (31%) | 3.733 (69%) |
| Dias corridos até a liberação, em média | 24,5 | 9,3 |
| Pagas em atraso | 45,2% | 0,6% |
| Multa e juros pagos | R$ 129,0 mil | R$ 1,9 mil |

- **O gargalo é o ateste.** Ele consome 46% do tempo de liberação. O Financeiro fica com menos de 10%.
- **Dois motivos somam 73% dos dias parados:** nota sem pedido de compra (39%) e ateste pendente no setor (34%).
- **Dois setores geram 77% dos encargos.** Centro Cirúrgico e Manutenção Predial recebem 25% das notas e pagam cerca de 40% delas em atraso.
- **O Centro Cirúrgico piorou em setembro.** O ateste levava perto de 13 dias até agosto e passou para cerca de 20 em setembro e outubro. Os dados mostram a mudança, mas não a causa.
- **Cinco dos 64 fornecedores** respondem por 52% das retenções por erro fiscal.
- **Em 31/12/2025, 201 notas estavam em aberto**, no valor de R$ 1,50 milhão, sendo R$ 185 mil já vencidos.

![Tempo por etapa](imagens/01-tempo-por-etapa.png)

![Motivos de retenção](imagens/02-motivos-de-retencao.png)

![Encargos por setor](imagens/03-encargos-por-setor.png)

![Ateste do Centro Cirúrgico](imagens/04-ateste-centro-cirurgico.png)

## O painel

| Onde trava | Causas |
| --- | --- |
| ![Prévia da página Onde trava](imagens/painel-2-onde-trava.png) | ![Prévia da página Causas](imagens/painel-3-causas.png) |

![Prévia da página Simulação e fila](imagens/painel-4-simulacao-e-fila.png)

As imagens do painel são prévias do layout, montadas com os números deste projeto. Não são capturas do Power BI Desktop, onde fontes e espaçamentos podem variar um pouco.

## Recomendações

| Ação | Efeito estimado sobre 2025 |
| --- | --- |
| Limitar o ateste a 7 dias corridos (5 úteis), com substituto definido | Atrasos de 730 para 411 notas e R$ 66 mil a menos em encargos |
| Exigir pedido de compra antes da entrega, com exceção registrada para urgências | Atrasos de 730 para 499 notas e R$ 41 mil a menos |
| As duas ações juntas | Atrasos de 730 para 154 notas e R$ 110 mil a menos, de um total de R$ 131 mil |

A simulação desconta do atraso cada dia economizado e mantém o tempo das outras etapas. É uma estimativa: na prática, a fila pode se deslocar para outra etapa. Outras ações são investigar o que mudou no Centro Cirúrgico em setembro e cobrar correção fiscal dos 5 fornecedores com mais erros.

## Como o projeto foi feito

1. **Limpeza (Power Query e Python):** 260 movimentações repetidas, 23 notas lançadas duas vezes, 31 pares de datas trocados, datas em dois formatos, valores gravados como texto e motivos digitados de jeitos diferentes.
2. **Consultas (SQL):** 8 perguntas de negócio em SQLite, com JOIN, GROUP BY, HAVING, CASE, subconsulta e uma CTE na simulação.
3. **Simulador (Excel):** encargos recalculados por nota, com limite de ateste, multa e juros editáveis.
4. **Modelo e painel (Power BI):** 3 tabelas fato que compartilham as mesmas dimensões, 50 medidas DAX (25 delas para textos, cores e comparações do painel) e 4 páginas, uma delas com simulação.

As decisões de tratamento estão comentadas em [`scripts/montar_sqlite.py`](scripts/montar_sqlite.py) e nas etapas do Power Query.

Uso IA como apoio para trazer eficiência, conferência e automatização para as minhas atividades na construção do código e do painel.

### Cuidados na leitura

- Os prazos são em dias corridos, porque é assim que o vencimento conta.
- Notas em aberto não entram no tempo médio. Por isso, novembro e dezembro parecem mais rápidos do que serão quando todas forem liberadas.
- Os encargos consideram só notas já pagas.

## Estrutura

```text
dados/brutos/    5 CSVs como saíram do sistema, com os problemas de qualidade
dados/           banco SQLite já tratado
sql/             8 consultas, uma por pergunta de negócio
excel/           simulador de encargos e tempo por setor, com fórmulas
powerbi/         projeto do Power BI (.pbip), com modelo e relatório em texto
scripts/         geração da base, limpeza, planilha, gráficos, identidade visual e conferência
docs/            números de conferência entre SQL e Power BI
imagens/         gráficos e prévias do painel usados neste README
```

## Como abrir o painel

1. Instale a versão atual do [Power BI Desktop](https://www.microsoft.com/pt-br/power-platform/products/power-bi/desktop).
2. Baixe o repositório em **Code > Download ZIP** e extraia em uma pasta de caminho curto, como `C:\Projetos`.
3. Abra `powerbi/SantaAurora.pbip`. O painel abre sem dados: clique em **Atualizar** para carregá-los. Se o Power BI pedir credenciais, escolha **Anônimo**. Se pedir nível de privacidade, escolha **Público**.
4. Para guardar o painel com os dados, use **Arquivo > Salvar como** e escolha `.pbix`.

Os dados vêm deste repositório. Para usar os arquivos do computador, troque o parâmetro `FonteDados` pelo caminho da pasta `dados\brutos\`, com a barra no final.

## Como reproduzir

```bash
pip install -r requirements.txt
python scripts/gerar_dados.py
python scripts/montar_sqlite.py
python scripts/gerar_planilha.py
python scripts/gerar_graficos.py
python scripts/conferir_numeros.py
```

## Autor

Vitor Argolo, em transição da área administrativa para análise de dados. [GitHub](https://github.com/VitorArgolo-BI)
