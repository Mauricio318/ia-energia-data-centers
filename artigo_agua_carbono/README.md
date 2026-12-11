# Pegadas de carbono e de água dos data centers no Brasil (2036)

Material suplementar do manuscrito **"Carbon and water footprints of AI-driven data center growth on a hydro-dominated grid: accounting conventions, cooling and siting in Brazil to 2036"**, de Mauricio Garcia Bimbu (UNIFESP) e Cláudio da Cunha Machado (IEE/USP).

Esta pasta é autocontida: não depende dos arquivos das outras pastas do repositório.

## Conteúdo

| Arquivo | Descrição |
|---|---|
| `modelo_agua_carbono.py` | Modelo completo: demanda 2036, pegadas de carbono e de água (direta e associada à eletricidade), convenções atribucional e consequencial, arquétipos de resfriamento e de localização, limiar ΔWUE/ΔPUE, Monte Carlo com índices de Sobol (Saltelli/Jansen), intervalos por bootstrap e cinco casos de robustez |
| `resultados_agua_carbono.json` | Saída completa do modelo (todos os números do artigo) |
| `evaporacao_sin_2001_2019.csv` | Evaporação líquida anual (m³/s) dos 157 reservatórios do SIN e de todos os reservatórios, 2001–2019 |
| `extrair_evaporacao_sin.py` | Reconstrói o CSV acima a partir da planilha da ANA |
| `requirements.txt` | Dependências |

## Como reproduzir

```
pip install -r requirements.txt
python3 modelo_agua_carbono.py
```

Semente fixa (20261210); N = 200.000 amostras base, 2,4 milhões de avaliações do modelo por saída. O script regrava `resultados_agua_carbono.json`, que deve sair idêntico ao versionado. Tempo de execução: alguns segundos.

## Principais premissas

- Demanda: D = Q · r · LF · 8760 h, com Q = 20,7 GW (fila de acesso, EPE), r ~ Triangular(0,10; 0,18; 0,40) e LF ~ U(0,5; 0,9). A moda de r fica entre os 13% da capacidade enfileirada nos EUA (2000–2019) que entrou em operação até 2024 e os 23% que estavam em operação ou ainda ativos (LBNL, Queued Up 2025).
- Evaporação atribuível à eletricidade (atribuição integral): 633,4 m³/s em 2019 nos reservatórios do SIN (ANA), sobre 626,3 TWh gerados (EPE, BEN 2020) = 31,9 m³/MWh.
- Consequencial: fração fóssil equivalente s = f_med + θ(1 − f_med); c = s · 589,5 kgCO₂e/MWh; w = s · w_th + (1 − s) · w_h.
- Resfriamento: evaporativo (PUE 1,15–1,35; WUE 1,0–2,0 L/kWh) ou chillers a ar em circuito fechado (PUE 1,30–1,60; WUE 0,05 L/kWh, igual ao teto do Redata, Lei 15.504/2026).

## Como citar

Garcia Bimbu, M.; da Cunha Machado, C. (2026). *Data and code: electricity demand, carbon and water footprints of AI-driven data centers in Brazil*, v1.0.0. Zenodo. https://doi.org/10.5281/zenodo.25108172

## Licença

Código: MIT (ver `LICENSE` na raiz do repositório). Dados e textos: CC BY 4.0.
