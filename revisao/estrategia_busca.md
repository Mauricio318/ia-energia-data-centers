# Estratégia de busca

Busca complementar realizada em **6 de dezembro de 2026**, com acesso institucional pelo Portal de Periódicos CAPES (CAFe).

## Scopus

```
TITLE-ABS-KEY(("data center*" OR datacenter* OR "data centre*") W/10 (electricity OR "energy consumption" OR "energy demand" OR "energy use" OR "power demand" OR "power consumption"))
AND TITLE-ABS-KEY("artificial intelligence" OR "generative AI" OR "large language model*" OR "AI workload*" OR "AI training" OR "AI inference" OR "AI model*" OR GPU* OR accelerator*)
```

Filtros: anos 2019–2026; tipo de documento artigo, artigo de conferência e revisão; idioma inglês ou português.
Resultado: **616 registros**.

## Web of Science Core Collection

Mesma lógica, com o campo `TS=`, o operador `NEAR/10` e os filtros `PY` (2019–2026), `DT` (artigo, anais, revisão) e `LA` (inglês, português).
Resultado: **393 registros**, dos quais 382 já estavam na Scopus.

## Triagem

- Títulos: 627 registros únicos; 553 excluídos (fora do escopo, por exemplo IA usada para *otimizar* data centers, ou eletrônica de potência sem relação com a demanda agregada).
- Verificação cruzada entre as bases: 4 registros relevantes recuperados.
- Resumos: 74 avaliados, segundo dois critérios de inclusão: (i) publicação revisada por pares; (ii) resultado quantitativo próprio sobre consumo de eletricidade, emissões ou eficiência de IA e data centers em escala de instalação, região ou sistema.
- 43 excluídos (20 sem estimativa própria; 6 restritos a componente; 17 por redundância ou escopo) e **31 incluídos** (ver `estudos_incluidos.csv`).

A triagem de títulos e resumos foi feita com apoio de uma ferramenta de IA generativa e revisada pelo autor; ver a Declaração de Uso de IA no artigo.
Contagens do fluxograma: `prisma_contagens.csv`.
