"""Carbon and water footprints of data-centre electricity demand in Brazil, 2036.

Self-contained model for the manuscript "Carbon and water footprints of AI-driven data
center growth on a hydro-dominated grid". Demand: D = Q r LF H. Footprints: on-site
(direct) and electricity-related (indirect) water, and carbon, under attributional and
consequential accounting conventions; Monte Carlo with Sobol indices.

Run: python3 modelo_agua_carbono.py   (numpy only; fixed seed)
"""
import json
import os

import numpy as np

SEED = 20261210
N = 200_000                     # base sample size (Saltelli); model runs = N*(k+2)
Q_GW, H = 20.7, 8760            # queued data-centre load (EPE); hours per year
EF_SIN = 0.0385                 # tCO2/MWh, SIN average 2023 (MCTI)
EF_FOS = 0.5895                 # tCO2e/MWh, SIN fossil-fleet average 2024 (IEMA)
EF_GAS = 0.390                  # tCO2e/MWh, gas combined cycle 2024 (IEMA)
F_AVG = EF_SIN / EF_FOS         # fossil-equivalent share of average SIN supply
W_GAS_TOWER = 205 * 3.785e-3    # m3/MWh, NGCC with cooling tower (Macknick 2012, median)
W_GAS_OT = 100 * 3.785e-3       # m3/MWh, NGCC once-through (Macknick 2012, median)
W_COAL_TOWER = 687 * 3.785e-3   # m3/MWh, coal generic tower (Macknick 2012, median)
WUE_AIR = 0.05                  # L/kWh, closed-loop air-cooled chillers

# Attributional water intensity of average Brazilian electricity (m3/MWh)
NET_EVAP_BR = 884.1             # m3/s, net evaporation of all artificial reservoirs, 2019 (ANA 2021 dataset)
NET_EVAP_SIN = 633.4            # m3/s, sum over the 157 reservoirs flagged SIN_ONS = "sim", 2019 (ANA 2021 dataset)
NET_EVAP_SIN_RANGE = (480.0, 801.8)  # m3/s, min and max of annual SIN totals, 2001-2019
GEN_2019_TWH = 626.3            # Brazilian electricity generation, 2019 (EPE, BEN 2020)
HYDRO_2019_TWH = 397.877        # hydropower generation, 2019 (EPE, BEN 2020, Table 2.6)
SEC_YR = 365.25 * 86400
WI_FULL = NET_EVAP_SIN * SEC_YR / (GEN_2019_TWH * 1e6)
HYDRO_SHARE = 0.609             # hydro share of generation, 2024 (MME)
WI_WEIGHTED = 1.72 * HYDRO_SHARE  # Liang (2026) hydro factor x hydro share

NAMES = ["r", "LF", "a", "theta", "w_th", "e", "WUE_ev", "PUE_ev", "PUE_air", "w_h"]


# Realization share r: mode 0.18, midway between the 13% of US queued capacity (2000-2019)
# that reached operation by end-2024 and the 23% that was operating or still active
# (LBNL Queued Up 2025); range 0.10-0.40 covers the 18-33% implied by EPE's 3.4 GW.
R_BASE = (0.10, 0.18, 0.40)
R_US_ONLY = (0.05, 0.13, 0.23)


def sample(rng, n, r_dist=R_BASE, e_min=0.0, e_max=1.0, wth=(W_GAS_OT, W_COAL_TOWER), wh=(0.0, 0.0)):
    return np.column_stack([
        rng.triangular(*r_dist, n),         # r      realization share of the queue
        rng.uniform(0.5, 0.9, n),           # LF     load factor
        rng.uniform(0.0, 1.0, n),           # a      share matched by additional renewables
        rng.uniform(0.0, 1.0, n),           # theta  thermal share of residual supply
        rng.uniform(*wth, n),               # w_th   thermal water consumption (m3/MWh)
        rng.uniform(e_min, e_max, n),       # e      evaporative share of IT load
        rng.uniform(1.0, 2.0, n),           # WUE_ev L/kWh
        rng.uniform(1.15, 1.35, n),         # PUE_ev
        rng.uniform(1.30, 1.60, n),         # PUE_air
        rng.uniform(*wh, n),                # w_h    marginal water of non-fossil residual supply (m3/MWh)
    ])


def parts(x):
    r, lf, a, th, wth, e, wue, pev, pair, wh = x.T
    D = Q_GW * r * lf * H / 1000.0                  # TWh, facility (grid) demand
    pue = e * pev + (1 - e) * pair
    E_it = D / pue                                  # TWh
    W_dir = E_it * (e * wue + (1 - e) * WUE_AIR)    # Mm3  (TWh x L/kWh)
    s = F_AVG + th * (1 - F_AVG)                    # fossil-equivalent share of residual supply
    res = D * (1 - a)                               # TWh not matched by additional renewables
    C = res * s * EF_FOS                            # MtCO2
    W_ind = res * (s * wth + (1 - s) * wh)          # Mm3  (TWh x m3/MWh)
    return D, C, W_dir, W_ind


def carbon(x):
    return parts(x)[1]


def water(x):
    _, _, wd, wi = parts(x)
    return wd + wi


def sobol(model, A, B):
    """First-order and total-order indices (Saltelli design, Jansen estimators)."""
    fA, fB = model(A), model(B)
    var = np.var(np.concatenate([fA, fB]), ddof=1)
    s1, st = [], []
    for i in range(A.shape[1]):
        ABi = A.copy()
        ABi[:, i] = B[:, i]
        f = model(ABi)
        s1.append(1 - np.mean((fB - f) ** 2) / (2 * var))
        st.append(np.mean((fA - f) ** 2) / (2 * var))
    return np.array(s1), np.array(st)


def sobol_ci(model, A, B, reps=200, seed=1):
    """Bootstrap 95% intervals for first-order indices."""
    rng = np.random.default_rng(seed)
    fA, fB = model(A), model(B)
    fAB = []
    for i in range(A.shape[1]):
        ABi = A.copy()
        ABi[:, i] = B[:, i]
        fAB.append(model(ABi))
    n = len(fA)
    est = []
    for _ in range(reps):
        idx = rng.integers(0, n, n)
        a, b = fA[idx], fB[idx]
        var = np.var(np.concatenate([a, b]), ddof=1)
        est.append([1 - np.mean((b - f[idx]) ** 2) / (2 * var) for f in fAB])
    est = np.array(est)
    return np.percentile(est, 2.5, axis=0), np.percentile(est, 97.5, axis=0)


def q(v):
    return [round(float(z), 2) for z in np.percentile(v, [5, 50, 95])]


def summarize(A):
    D, C, Wd, Wi = parts(A)
    W = Wd + Wi
    return {"D_TWh": q(D), "C_Mt": q(C), "W_dir_Mm3": q(Wd), "W_ind_Mm3": q(Wi), "W_tot_Mm3": q(W),
            "indirect_share_median": round(float(np.median(Wi / W)), 2),
            "P(W_ind>W_dir)": round(float(np.mean(Wi > Wd)), 3),
            "rho_C_W": round(float(np.corrcoef(C, W)[0, 1]), 2),
            "W_ind_full_attribution_Mm3": q(D * WI_FULL)}


def main():
    out = {"WI_full_m3_per_MWh": round(WI_FULL, 1), "WI_full_per_hydro_MWh": round(WI_FULL * GEN_2019_TWH / HYDRO_2019_TWH, 1), "WI_full_range_2001_2019": [round(v * SEC_YR / (GEN_2019_TWH * 1e6), 1) for v in NET_EVAP_SIN_RANGE], "SIN_share_2019": round(NET_EVAP_SIN / NET_EVAP_BR, 3), "WI_weighted_m3_per_MWh": round(WI_WEIGHTED, 2),
           "W_gas_tower": round(W_GAS_TOWER, 3), "W_gas_ot": round(W_GAS_OT, 3),
           "W_coal_tower": round(W_COAL_TOWER, 3), "F_avg": round(F_AVG, 4)}

    # Deterministic accounting matrix, Scenario A (30 TWh facility demand, PUE 1.3)
    D = 30.0
    E_it = D / 1.3
    out["scenarioA"] = {
        "E_it_TWh": round(E_it, 2),
        "direct_evap_1.8_Mm3": round(E_it * 1.8, 1),
        "direct_air_0.05_Mm3": round(E_it * WUE_AIR, 2),
        "attrib": {"C_Mt": round(D * EF_SIN, 2), "W_instream": 0.0,
                   "W_weighted": round(D * WI_WEIGHTED, 1), "W_full": round(D * WI_FULL, 0)},
        "conseq_gas": {"C_Mt": round(D * EF_GAS, 2), "W": round(D * W_GAS_TOWER, 1)},
        "conseq_fossil": {"C_Mt": round(D * EF_FOS, 2), "W": round(D * W_COAL_TOWER, 1)},
    }

    # Site archetypes at equal IT output: 100 MW IT, load factor 0.8
    E_it = 0.1 * 0.8 * H / 1000
    ar = {}
    for name, pue, wue, sup in (("grid, evaporative", 1.25, 1.8, "grid"), ("grid, air-cooled", 1.45, WUE_AIR, "grid"),
                                ("wind, evaporative", 1.25, 1.8, "wind"), ("wind, air-cooled", 1.45, WUE_AIR, "wind")):
        Df = E_it * pue
        wd = E_it * wue
        if sup == "grid":
            ar[name] = {"TWh": round(Df, 3), "W_dir": round(wd, 3), "W_ind_gas": round(Df * W_GAS_TOWER, 3),
                        "W_tot_gas": round(wd + Df * W_GAS_TOWER, 3), "C_gas_kt": round(Df * EF_GAS * 1000, 0),
                        "W_ind_full": round(Df * WI_FULL, 2), "W_tot_full": round(wd + Df * WI_FULL, 2),
                        "C_attrib_kt": round(Df * EF_SIN * 1000, 1)}
        else:
            ar[name] = {"TWh": round(Df, 3), "W_dir": round(wd, 3), "W_ind": 0.0, "C_kt": 0.0}
    g_e, g_a = ar["grid, evaporative"], ar["grid, air-cooled"]
    saved = g_e["W_tot_gas"] - g_a["W_tot_gas"]
    extra_c = (g_a["C_gas_kt"] - g_e["C_gas_kt"]) * 1000
    out["archetypes"] = ar
    out["trade"] = {"water_saved_Mm3": round(saved, 3), "saved_pct": round(100 * saved / g_e["W_tot_gas"], 1),
                    "extra_CO2_t": extra_c, "m3_per_tCO2": round(saved * 1e6 / extra_c, 1),
                    "direct_cut_pct": round(100 * (1 - g_a["W_dir"] / g_e["W_dir"]), 1),
                    "extra_energy_pct": round(100 * (1.45 / 1.25 - 1), 1)}

    # Break-even marginal water intensity for switching evaporative -> air cooling
    out["breakeven"] = {"w_star_archetypes": round((1.8 - WUE_AIR) / (1.45 - 1.25), 2),
                        "w_star_range": [round((1.0 - WUE_AIR) / 0.30, 1), round((2.0 - WUE_AIR) / 0.10, 1)],
                        "hydro_fraction_of_avg_evap_at_w_star": round(((1.8 - WUE_AIR) / 0.20) / (WI_FULL * GEN_2019_TWH / HYDRO_2019_TWH), 3)}

    # Liang (2026) benchmark: ~550 MW IT, PUE 1.5, WUE 1.8 L/kWh, full load
    E_l = 0.55 * H / 1000
    out["liang_benchmark"] = {"direct": round(E_l * 1.8, 2), "indirect_gas": round(E_l * 1.5 * W_GAS_TOWER, 2),
                              "total": round(E_l * 1.8 + E_l * 1.5 * W_GAS_TOWER, 1), "liang_total": 16.1}

    # Monte Carlo, base case (no prior on cooling)
    rng = np.random.default_rng(SEED)
    A, B = sample(rng, N), sample(rng, N)
    out["MC_base"] = summarize(A)
    out["model_evaluations_per_output"] = N * (len(NAMES) + 2)
    for lab, m in (("carbon", carbon), ("water", water)):
        s1, st = sobol(m, A, B)
        lo, hi = sobol_ci(m, A[:50_000], B[:50_000])
        out[f"sobol_{lab}"] = {n: {"S1": round(float(a), 3), "ST": round(float(b), 3),
                                   "S1_95ci_N50k": [round(float(l), 3), round(float(h), 3)]}
                               for n, a, b, l, h in zip(NAMES, s1, st, lo, hi)}
    s1w, _ = sobol(water, A, B)
    out["water_grouped_S1"] = {"demand(r,LF)": round(float(s1w[0] + s1w[1]), 2),
                               "supply(a,theta,w_th,w_h)": round(float(s1w[2] + s1w[3] + s1w[4] + s1w[9]), 2),
                               "cooling(e,WUE,PUE)": round(float(s1w[5:9].sum()), 2)}
    edges = np.arange(0, 125, 5.0)
    _, _, wd, wi = parts(A)
    cnt, _ = np.histogram(np.clip(wd + wi, 0, 119.99), bins=edges)
    out["hist_W"] = (cnt / cnt.sum()).round(4).tolist()

    # Robustness variants
    rob = {}
    for name, kw in (("closed-loop fleet, e~U(0,0.4)", dict(e_max=0.4)),
                     ("Redata-compliant fleet, all air-cooled (e=0)", dict(e_max=0.0)),
                     ("realization from US data only, Tri(0.05,0.13,0.23)", dict(r_dist=R_US_ONLY)),
                     ("thermal freshwater down to 0 (seawater once-through)", dict(wth=(0.0, W_COAL_TOWER))),
                     ("non-zero marginal hydro water, w_h~U(0,1.72)", dict(wh=(0.0, 1.72)))):
        g = np.random.default_rng(SEED + 1)
        A2, B2 = sample(g, N // 2, **kw), sample(g, N // 2, **kw)
        s1, _ = sobol(water, A2, B2)
        s1c, _ = sobol(carbon, A2, B2)
        rob[name] = {**summarize(A2), "S1_water": {n: round(float(v), 2) for n, v in zip(NAMES, s1)},
                     "S1_carbon_a_theta": [round(float(s1c[2]), 2), round(float(s1c[3]), 2)]}
    out["robustness"] = rob

    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "resultados_agua_carbono.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
