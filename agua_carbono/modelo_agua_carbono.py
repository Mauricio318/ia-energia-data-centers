"""Carbon and water footprints of data-centre electricity demand in Brazil, 2036.

Extends the demand model of monte_carlo_brasil.py with on-site (direct) and
off-site (indirect, electricity-related) water consumption, under two accounting
conventions. Run: python3 modelo_agua_carbono.py  (numpy only; fixed seed)
"""
import json
import numpy as np

SEED = 20261210
N = 200_000
Q_GW, H = 20.7, 8760
EF_SIN, EF_FOSSIL = 0.0385, 0.5895          # tCO2/MWh (MCTI 2023; IEMA 2024)

# Attributional water intensity of average SIN electricity (m3/MWh)
NET_EVAP_BR = 885.0          # m3/s, 2019 (ANA 2021)
SIN_AREA_SHARE = 0.72        # SIN reservoirs, share of evaporating area (ANA 2021)
GEN_2019_TWH = 626.0         # total Brazilian generation 2019
SEC_YR = 365.25 * 86400
WI_FULL = NET_EVAP_BR * SIN_AREA_SHARE * SEC_YR / (GEN_2019_TWH * 1e6)   # m3/MWh
HYDRO_SHARE = 0.55           # approx. hydro share of generation
WI_WEIGHTED = 1.72 * HYDRO_SHARE   # Liang (2026) hydro factor x hydro share

NAMES = ["r", "LF", "a", "theta", "e", "WUE_ev", "w_th", "PUE_ev", "PUE_air"]


def sample(rng, n):
    return np.column_stack([
        rng.triangular(0.10, 0.235, 0.40, n),   # r   realization share of queue
        rng.uniform(0.5, 0.9, n),               # LF  load factor
        rng.uniform(0.0, 1.0, n),               # a   additional renewable share
        rng.uniform(0.0, 1.0, n),               # theta thermal share of residual supply
        rng.uniform(0.0, 1.0, n),               # e   share of IT load with evaporative cooling
        rng.uniform(1.0, 2.0, n),               # WUE of evaporative cooling (L/kWh)
        rng.uniform(0.75, 2.6, n),              # thermal water consumption (m3/MWh)
        rng.uniform(1.15, 1.35, n),             # PUE evaporative
        rng.uniform(1.30, 1.60, n),             # PUE air-cooled chillers
    ])


WUE_AIR = 0.05  # L/kWh, closed-loop air-cooled chillers


def parts(x):
    r, lf, a, th, e, wue, wth, pev, pair = x.T
    D = Q_GW * r * lf * H / 1000.0                       # TWh (facility)
    pue = e * pev + (1 - e) * pair
    E_it = D / pue                                       # TWh
    W_dir = E_it * (e * wue + (1 - e) * WUE_AIR)         # Mm3 (TWh x L/kWh = 1e6 m3)
    res = D * (1 - a)
    ef = EF_SIN + th * (EF_FOSSIL - EF_SIN)
    C = res * ef                                         # MtCO2
    W_ind = res * th * wth                               # Mm3 (TWh x m3/MWh)
    return D, C, W_dir, W_ind


def carbon(x): return parts(x)[1]
def water(x): _, _, wd, wi = parts(x); return wd + wi


def sobol(model, A, B):
    fA, fB = model(A), model(B)
    var = np.var(np.concatenate([fA, fB]), ddof=1)
    s1, st = [], []
    for i in range(A.shape[1]):
        ABi = A.copy(); ABi[:, i] = B[:, i]
        f = model(ABi)
        s1.append(1 - np.mean((fB - f) ** 2) / (2 * var))
        st.append(np.mean((fA - f) ** 2) / (2 * var))
    return s1, st


def q(v):
    p = np.percentile(v, [5, 50, 95]); return [round(float(z), 2) for z in p]


def main():
    out = {"WI_full_m3_per_MWh": round(WI_FULL, 1), "WI_weighted_m3_per_MWh": round(WI_WEIGHTED, 2)}
    # Deterministic accounting matrix, Scenario A (30 TWh facility, PUE 1.3)
    D = 30.0; E_it = D / 1.3
    mat = {}
    for cool, wue in (("evaporative 1.8 L/kWh", 1.8), ("air-cooled 0.05 L/kWh", 0.05)):
        wd = E_it * wue
        mat[cool] = {
            "direct_Mm3": round(wd, 2),
            "attrib_instream": {"C_Mt": round(D * EF_SIN, 2), "W_ind_Mm3": 0.0},
            "attrib_weighted": {"C_Mt": round(D * EF_SIN, 2), "W_ind_Mm3": round(D * WI_WEIGHTED, 1)},
            "attrib_full": {"C_Mt": round(D * EF_SIN, 2), "W_ind_Mm3": round(D * WI_FULL, 0)},
            "conseq_gasCC": {"C_Mt": round(D * 0.39, 2), "W_ind_Mm3": round(D * 0.75, 1)},
            "conseq_fossilavg": {"C_Mt": round(D * EF_FOSSIL, 2), "W_ind_Mm3": round(D * 2.6, 1)},
            "conseq_newwind": {"C_Mt": 0.0, "W_ind_Mm3": 0.0},
        }
    out["scenarioA_matrix"] = mat

    # Site archetypes: 100 MW IT, LF 0.8 -> IT energy
    E_it = 0.1 * 0.8 * H / 1000  # TWh
    arche = {
        "SP grid, evaporative": dict(pue=1.25, wue=1.8, sup="grid"),
        "SP grid, air-cooled": dict(pue=1.45, wue=0.05, sup="grid"),
        "CE dedicated wind, air-cooled": dict(pue=1.45, wue=0.05, sup="wind"),
        "CE dedicated wind, evaporative": dict(pue=1.25, wue=1.8, sup="wind"),
    }
    ar = {}
    for k, v in arche.items():
        Df = E_it * v["pue"]; wd = E_it * v["wue"]
        if v["sup"] == "grid":
            ar[k] = {"facility_TWh": round(Df, 3), "direct_Mm3": round(wd, 3),
                     "C_attrib_Mt": round(Df * EF_SIN, 3), "C_conseq_gas_Mt": round(Df * 0.39, 3),
                     "Wind_conseq_gas_Mm3": round(Df * 0.75, 3), "Wind_attrib_full_Mm3": round(Df * WI_FULL, 2)}
        else:
            ar[k] = {"facility_TWh": round(Df, 3), "direct_Mm3": round(wd, 3), "C_Mt": 0.0, "Wind_Mm3": 0.0}
    out["archetypes_100MW_IT"] = ar

    rng = np.random.default_rng(SEED)
    A, B = sample(rng, N), sample(rng, N)
    D, C, Wd, Wi = parts(A)
    W = Wd + Wi
    out["MC"] = {"D_TWh": q(D), "C_Mt": q(C), "W_dir_Mm3": q(Wd), "W_ind_Mm3": q(Wi), "W_tot_Mm3": q(W),
                 "share_indirect_median": round(float(np.median(Wi / W)), 2),
                 "P(W_ind > W_dir)": round(float(np.mean(Wi > Wd)), 3),
                 "corr_C_W": round(float(np.corrcoef(C, W)[0, 1]), 2)}
    for lab, m in (("carbon", carbon), ("water", water)):
        s1, st = sobol(m, A, B)
        out[f"sobol_{lab}"] = {n: [round(float(a), 3), round(float(b), 3)] for n, a, b in zip(NAMES, s1, st)}
    print(json.dumps(out, indent=1))
    json.dump(out, open("resultados_agua_carbono.json", "w"), indent=1)


if __name__ == "__main__":
    main()
