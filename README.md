# O custo energético da expansão da IA: dados e código

Material suplementar do artigo **"O Custo Energético da Expansão da IA: Demanda de Eletricidade de Data Centers, Eficiência e Efeito Rebote"**, de Mauricio Garcia Bimbu (ORCID [0009-0003-8798-4283](https://orcid.org/0009-0003-8798-4283)).

O artigo é uma revisão de escopo sobre a demanda de eletricidade de data centers e da IA, com um estudo de caso do Brasil e cenários próprios de demanda e emissões até 2036.

## Conteúdo

```
revisao/
  estrategia_busca.md       strings de busca (Scopus e Web of Science), filtros e critérios
  prisma_contagens.csv      números do fluxograma PRISMA-ScR (Fig. 1)
  estudos_incluidos.csv     os 31 estudos incluídos pela busca, com o tema da Tabela I
cenarios/
  cenarios_brasil.py        script dos cenários do Brasil (Tabela III e Fig. 5)
  entradas.csv              parâmetros usados, com valor, unidade, rótulo e fonte
  resultados_demanda_anual.csv   demanda anual por cenário, 2024–2036
  resultados_2036.csv       demanda, participação e emissões em 2036
  sensibilidade_fator_carga.csv  sensibilidade das filas ao fator de carga (0,5 a 0,9)
  saida_completa.json       saída completa do script
  monte_carlo_brasil.py     avaliação probabilística (Monte Carlo + índices de Sobol)
  monte_carlo_resultados.json  distribuições, índices de Sobol e testes de robustez
  monte_carlo_sobol.csv     índices de Sobol de 1ª ordem e totais
```

## Como reproduzir os cenários

Os cenários determinísticos requerem apenas Python 3 (biblioteca padrão):

```bash
python3 cenarios/cenarios_brasil.py
```

O script imprime os resultados e regrava os arquivos CSV da pasta `cenarios/`.

### Cenários

| Cenário | Descrição |
|---|---|
| A: PDE | Grandes data centers do PDE 2036: 3 TWh (2026) → 30 TWh (2036), interpolado por CAGR |
| B: Brasscom | Todos os data centers: 11,3 TWh (2024) → 27,3 TWh (2029); depois, desaceleração linear até 3,4% a.a. em 2036 (extrapolação deste trabalho) |
| C1: pedidos ONS | 7,04 GW de pedidos de data centers validados × fator de carga 0,7 × 8.760 h |
| C2: fila PNAST | 20,7 GW de carga de data centers na política de acesso × fator de carga 0,7 × 8.760 h |

Emissões = energia × fator de emissão, com três fatores: médio do SIN (38,5 kgCO₂/MWh, MCTI, 2023), térmica a gás em ciclo combinado (390 kgCO₂e/MWh) e média das térmicas fósseis do SIN (589,5 kgCO₂e/MWh), ambos do IEMA, ano-base 2024.

**Sensibilidade:** com fator de carga entre 0,5 e 0,9, C1 vai de 31 a 55 TWh e C2 de 91 a 163 TWh. Como o PDE expressa os data centers em demanda média (3,4 GW ≈ 30 TWh), a taxa de realização implícita da fila de 20,7 GW fica entre 18% e 33% (24% com fator de carga 0,7).

### Avaliação probabilística (Monte Carlo)

`python3 cenarios/monte_carlo_brasil.py` (requer `numpy`; semente fixa).

Modelo: D = Q·r·FC·8760 h e E = D·(1−a)·FE_res, com Q = 20,7 GW (fila de acesso), r ~ Triangular(0,10; 0,18; 0,40), FC ~ U(0,5; 0,9), a (adicionalidade renovável) ~ U(0; 1) e FE_res ~ U(0,0385; 0,5895) t/MWh. Índices de Sobol estimados com desenho de Saltelli e estimadores de Jansen (N = 200.000).

A moda de r fica entre os 13% da capacidade enfileirada nos EUA (2000–2019) que entrou em operação comercial até 2024 e os 23% que estavam em operação ou ainda ativos (LBNL, Queued Up 2025).

Resultados para 2036: demanda mediana 27,4 TWh (90%: 15,7–46,5); emissões medianas 3,3 MtCO₂ (90%: 0,3–13,0). As entradas do lado da oferta (a e FE_res) explicam ~69% da variância das emissões (1ª ordem), contra ~11% da demanda; a ordenação se mantém em cinco testes de robustez com distribuições alternativas. Um deles usa apenas os dados da fila dos EUA, r ~ Triangular(0,05; 0,13; 0,23), sem a premissa da EPE: a demanda mediana cai para 16,8 TWh (90%: 9,1–27,4), abaixo do PDE, e as emissões medianas para 2,0 MtCO₂.

**Limitações:** não é um modelo de despacho; os fatores de emissão são constantes; o fator de carga de 0,7 é uma premissa; C1 e C2 supõem realização integral e são tetos.

Todos os valores rotulados como *projetado* derivam de fontes de terceiros ou de premissas aqui declaradas. As fontes completas estão nas referências do artigo.

## Licença

- Código: MIT (ver `LICENSE`).
- Dados e textos: CC BY 4.0.

## Como citar

Ver `CITATION.cff`. Enquanto o artigo estiver em avaliação, cite este repositório.

## English summary

Supplementary data and code for the manuscript *Efficiency gains versus absolute growth in AI-driven data center electricity demand: an evidence-graded synthesis and a probabilistic assessment for Brazil*. `revisao/` holds the search strategy, PRISMA-ScR counts and the 31 included studies; `cenarios/` holds the deterministic scenarios (`cenarios_brasil.py`) and the Monte Carlo / Sobol analysis (`monte_carlo_brasil.py`) with all outputs. File and variable names are in Portuguese; `entradas.csv` documents every input with its source.

## Outro artigo: pegadas de carbono e de água

Versão arquivada: [doi:10.5281/zenodo.25108172](https://doi.org/10.5281/zenodo.25108172) (v1.0.0).

O material do artigo sobre as pegadas de carbono e de água dos data centers no Brasil está na pasta autocontida [`artigo_agua_carbono/`](artigo_agua_carbono/), com README próprio.
