"""Cenarios de demanda e emissoes de data centers no Brasil, 2024-2036.

Fontes (todas citadas no artigo):
- PDE 2036 (EPE/MME): grandes DCs 3 TWh (2026) -> 30 TWh (2036); consumo total 979 TWh em 2036.
- Caderno de Transmissao PDE 2036: PNAST com 20,7 GW de carga de DCs; EPE considera 3,4 GW
  de demanda MEDIA de DCs (equivale aos ~30 TWh do PDE).
- Brasscom: 11,3 TWh em 2024; 27,3 TWh em 2029.
- ONS (Decreto 12.772): 38 pedidos de DCs validados, ~7,04 GW.
- Fatores de emissao: SIN medio 38,5 kgCO2/MWh (MCTI, 2023); termica gas ciclo combinado
  390 kgCO2e/MWh e media termica fossil do SIN 589,5 kgCO2e/MWh (IEMA, ano-base 2024);
  media EUA ~348 gCO2/kWh (Guidi et al.).
- Taxa de realizacao de filas: 13% em operacao comercial (EUA, capacidade enfileirada 2000-2019;
  10% ainda ativos, 77% retirados; Rand et al.); implicita EPE 3,4/20,7.
"""
import json

years = list(range(2024, 2037))
TOTAL_2036 = 979.0  # TWh, PDE 2036

def cagr(a, b, n):
    return (b / a) ** (1 / n) - 1

# Cenario A - PDE (grandes DCs novos): 3 TWh 2026 -> 30 TWh 2036
gA = cagr(3, 30, 10)
A = {y: 3 * (1 + gA) ** (y - 2026) for y in years if y >= 2026}

# Cenario B - Brasscom (todos os DCs): 11,3 (2024) -> 27,3 (2029), depois crescimento
# desacelerando linearmente ate a taxa do consumo nacional (3,4%/ano) em 2036
gB = cagr(11.3, 27.3, 5)
B = {}
v = 11.3
for y in years:
    if y == 2024:
        B[y] = v; continue
    if y <= 2029:
        g = gB
    else:
        frac = (y - 2029) / (2036 - 2029)
        g = gB + (0.034 - gB) * frac
    v *= (1 + g)
    B[y] = v

# Cenario C - fila PNAST (carga solicitada de DCs), energia anual em 2036
HOURS = 8760
def energy(gw, lf):
    return gw * lf * HOURS / 1000  # TWh

fila = {
    "C1_ONS_7GW_realizado13": energy(7.04 * 0.13, 0.7),
    "C2_EPE_3.4GW_lf1": energy(3.4, 1.0),
    "C3_ONS_7GW_lf0.7": energy(7.04, 0.7),
    "C4_PNAST_20.7GW_realizado13_lf0.7": energy(20.7 * 0.13, 0.7),
    "C5_PNAST_20.7GW_lf0.7": energy(20.7, 0.7),
}
implied_lf_pde = 30 / (3.4 * HOURS / 1000)  # ~1,0: confirma que 3,4 GW e demanda media
real_epe = 3.4 / 20.7  # comparacao direta (media vs. potencia solicitada): subestima

# Sensibilidade ao fator de carga (FC): energia das filas e realizacao implicita
# (potencia instalada equivalente aos 3,4 GW medios = 3,4/FC, dividida pelos 20,7 GW da fila)
sens = []
for lf in (0.5, 0.6, 0.7, 0.8, 0.9):
    sens.append({"FC": lf,
                 "C1_ONS_7.04GW_TWh": round(energy(7.04, lf), 1),
                 "C2_PNAST_20.7GW_TWh": round(energy(20.7, lf), 1),
                 "GW_instalados_equiv_3.4GW_medios": round(3.4 / lf, 2),
                 "realizacao_implicita_fila_%": round(100 * 3.4 / lf / 20.7, 1)})

EF = {"SIN_medio": 0.0385, "gas_CC": 0.390, "fossil_medio": 0.5895, "EUA_medio": 0.348}

def em(twh, ef):
    return twh * ef  # MtCO2 (TWh * t/MWh = Mt)

out = {
    "gA": gA, "gB": gB,
    "A": {y: round(x, 2) for y, x in A.items()},
    "B": {y: round(x, 2) for y, x in B.items()},
    "fila_TWh_2036": {k: round(x, 1) for k, x in fila.items()},
    "implied_lf_pde": implied_lf_pde, "real_epe": real_epe,
    "sensibilidade_FC": sens,
}
scen2036 = {"A_PDE": A[2036], "B_Brasscom": B[2036], "C_ONS7GW": fila["C3_ONS_7GW_lf0.7"],
            "C_PNAST20.7": fila["C5_PNAST_20.7GW_lf0.7"]}
tab = {}
for k, twh in scen2036.items():
    tab[k] = {"TWh": round(twh, 1), "share_%": round(100 * twh / TOTAL_2036, 1),
              **{f"Mt_{e}": round(em(twh, f), 2) for e, f in EF.items()},
              "evitado_vs_EUA_Mt": round(em(twh, EF["EUA_medio"] - EF["SIN_medio"]), 1)}
out["tab2036"] = tab
# acumulado 2026-2036 do cenario A
cumA = sum(A[y] for y in range(2026, 2037))
out["cumA_TWh"] = round(cumA, 1)
out["cumA_Mt"] = {e: round(em(cumA, f), 1) for e, f in EF.items()}
# comparacao com emissoes termicas fosseis do SIN 2024 (23,2 Mt)
out["A_fossil_vs_SIN2024_%"] = round(100 * em(A[2036], EF["fossil_medio"]) / 23.2, 0)
out["razao_EF_fossil_sin"] = round(EF["fossil_medio"] / EF["SIN_medio"], 1)
print(json.dumps(out, indent=1, ensure_ascii=False))

# ---------------------------------------------------------------------------
# Exporta resultados em CSV (pasta do proprio script)
import csv, os
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "resultados_demanda_anual.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["ano", "cenario_A_PDE_TWh", "cenario_B_Brasscom_TWh", "B_e_extrapolacao"])
    for y in years:
        w.writerow([y, round(A[y], 2) if y in A else "", round(B[y], 2), "sim" if y > 2029 else "nao"])
with open(os.path.join(here, "resultados_2036.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    cols = ["TWh", "share_%", "Mt_SIN_medio", "Mt_gas_CC", "Mt_fossil_medio", "Mt_EUA_medio", "evitado_vs_EUA_Mt"]
    w.writerow(["cenario"] + cols)
    for k, row in tab.items():
        w.writerow([k] + [row[c] for c in cols])
with open(os.path.join(here, "sensibilidade_fator_carga.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(list(sens[0].keys()))
    for row in sens:
        w.writerow(list(row.values()))
