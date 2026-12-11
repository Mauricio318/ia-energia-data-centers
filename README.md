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

Modelo: D = Q·r·FC·8760 h e E = D·(1−a)·FE_res, com Q = 20,7 GW (fila de acesso), r ~ Triangular(0,10; 0,235; 0,40), FC ~ U(0,5; 0,9), a (adicionalidade renovável) ~ U(0; 1) e FE_res ~ U(0,0385; 0,5895) t/MWh. Índices de Sobol estimados com desenho de Saltelli e estimadores de Jansen (N = 200.000).

Resultados para 2036: demanda mediana 30,3 TWh (90%: 17,1–48,1); emissões medianas 3,6 MtCO₂ (90%: 0,3–13,9). As entradas do lado da oferta (a e FE_res) explicam ~71% da variância das emissões (1ª ordem), contra ~10% da demanda; a ordenação se mantém em cinco testes de robustez com distribuições alternativas. Um deles ancora a taxa de realização apenas na fila dos EUA, r ~ Triangular(0,05; 0,23; 0,50), sem usar a premissa da EPE: a demanda mediana fica em 31,6 TWh (90%: 13,7–56,9), próxima do PDE.

**Limitações:** não é um modelo de despacho; os fatores de emissão são constantes; o fator de carga de 0,7 é uma premissa; C1 e C2 supõem realização integral e são tetos.

Todos os valores rotulados como *projetado* derivam de fontes de terceiros ou de premissas aqui declaradas. As fontes completas estão nas referências do artigo.

## Licença

- Código: MIT (ver `LICENSE`).
- Dados e textos: CC BY 4.0.

## Como citar

Ver `CITATION.cff`. Enquanto o artigo estiver em avaliação, cite este repositório.

## English summary

Supplementary data and code for the manuscript *Efficiency gains versus absolute growth in AI-driven data center electricity demand: an evidence-graded synthesis and a probabilistic assessment for Brazil*. `revisao/` holds the search strategy, PRISMA-ScR counts and the 31 included studies; `cenarios/` holds the deterministic scenarios (`cenarios_brasil.py`) and the Monte Carlo / Sobol analysis (`monte_carlo_brasil.py`) with all outputs. File and variable names are in Portuguese; `entradas.csv` documents every input with its source.

## Pegadas de carbono e de água (agua_carbono/)

`python3 agua_carbono/modelo_agua_carbono.py` (requer numpy; semente fixa) estende o modelo de demanda com o consumo de água no local (resfriamento) e fora dele (geração de eletricidade), sob as convenções atribucional e consequencial. Inclui a matriz de contabilidade do Cenário A (30 TWh), os arquétipos de localização (São Paulo na rede e Ceará com eólica dedicada) e o Monte Carlo com índices de Sobol para carbono e água. Resultados em `agua_carbono/resultados_agua_carbono.json`.

`agua_carbono/evaporacao_sin_2001_2019.csv`: evaporação líquida anual (m³/s) somada sobre os 157 reservatórios marcados como integrantes do SIN (coluna `SIN_ONS = sim`) e sobre todos os reservatórios, a partir da planilha da ANA `evp_liquida_reservatorios_anualOK2.xlsx` (catálogo SNIRH, registro c5b45a6e-69df-4a26-9dd9-846160b10e2a). A soma de todos os reservatórios reproduz o total nacional publicado pela ANA em cada ano.
