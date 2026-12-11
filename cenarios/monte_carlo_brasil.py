"""Probabilistic assessment of data-centre electricity demand and emissions in Brazil, 2036.

Propagates the four uncertain inputs of the deterministic scenarios (cenarios_brasil.py)
through Monte Carlo sampling and attributes output variance to each input with first-order
and total-order Sobol indices (Saltelli sampling, Jansen estimators).

Inputs (see entradas.csv for sources):
  Q    data-centre load registered in the PNAST access queue      20.7 GW (fixed, observed)
  r    share of queued capacity that is built and operating        triangular(0.10, 0.18, 0.40)
       anchors: 13% of US capacity queued in 2000-2019 reached commercial operation by
       end-2024 and another 10% was still active (LBNL Queued Up 2025);
       EPE's 3.4 GW of average demand implies 18-33% for load factors 0.9-0.5
  LF   annual load factor of the built capacity                    uniform(0.5, 0.9)
  a    share of data-centre consumption matched by additional       uniform(0, 1)
       renewable generation (would not exist without the load)
  EF   CO2 intensity of the generation serving the remainder        uniform(0.0385, 0.5895) t/MWh
       bounds: SIN average 2023 (MCTI) and SIN fossil-fleet average 2024 (IEMA)

Outputs: annual demand D (TWh) and emissions E (MtCO2) in 2036.
Run: python3 monte_carlo_brasil.py   (numpy only; seed fixed for reproducibility)
"""
import csv
import json
import os

import numpy as np

SEED = 20261206
N = 200_000          # base sample size for Saltelli (total model runs = N * (k + 2))
Q_GW = 20.7
HOURS = 8760
EF_US = 0.348        # t/MWh, US average (Guidi et al.)
TOTAL_2036 = 979.0   # TWh, PDE 2036 national consumption

NAMES = ["r", "LF", "a", "EF"]


def sample(rng, n):
    r = rng.triangular(0.10, 0.18, 0.40, n)
    lf = rng.uniform(0.5, 0.9, n)
    a = rng.uniform(0.0, 1.0, n)
    ef = rng.uniform(0.0385, 0.5895, n)
    return np.column_stack([r, lf, a, ef])


def demand(x):
    return Q_GW * x[:, 0] * x[:, 1] * HOURS / 1000.0  # TWh


def emissions(x):
    return demand(x) * (1.0 - x[:, 2]) * x[:, 3]  # MtCO2 (TWh x t/MWh)


def sobol(model, A, B):
    """First-order (S1) and total-order (ST) indices, Jansen estimators."""
    fA, fB = model(A), model(B)
    var = np.var(np.concatenate([fA, fB]), ddof=1)
    s1, st = [], []
    for i in range(A.shape[1]):
        ABi = A.copy()
        ABi[:, i] = B[:, i]
        fABi = model(ABi)
        s1.append(1.0 - np.mean((fB - fABi) ** 2) / (2.0 * var))
        st.append(np.mean((fA - fABi) ** 2) / (2.0 * var))
    return s1, st


def summary(v):
    p = np.percentile(v, [5, 25, 50, 75, 95])
    return {"mean": float(v.mean()), "p5": float(p[0]), "p25": float(p[1]),
            "median": float(p[2]), "p75": float(p[3]), "p95": float(p[4])}


def main():
    rng = np.random.default_rng(SEED)
    A = sample(rng, N)
    B = sample(rng, N)
    D, E = demand(A), emissions(A)

    out = {
        "seed": SEED, "N": N,
        "demand_TWh": summary(D),
        "demand_share_of_2036_consumption_%": summary(100 * D / TOTAL_2036),
        "emissions_MtCO2": summary(E),
        "P(D > 30 TWh, PDE)": float(np.mean(D > 30.0)),
        "P(emissions above US-average intensity)": float(np.mean((1 - A[:, 2]) * A[:, 3] > EF_US)),
        "P(E < 2 Mt)": float(np.mean(E < 2.0)),
        "P(E > 10 Mt)": float(np.mean(E > 10.0)),
    }
    for label, model in (("demand", demand), ("emissions", emissions)):
        s1, st = sobol(model, A, B)
        out[f"sobol_{label}"] = {n: {"S1": round(float(a), 3), "ST": round(float(b), 3)}
                                 for n, a, b in zip(NAMES, s1, st)}

    # Robustness of the variance ranking to alternative input distributions
    def alt(mod):
        def f(rng, n):
            x = sample(rng, n)
            mod(rng, x, n)
            return x
        return f
    variants = {
        "EF triangular, mode at gas combined cycle": alt(lambda g, x, n: x.__setitem__((slice(None), 3), g.triangular(0.0385, 0.39, 0.5895, n))),
        "additionality Beta(2,5), mostly low": alt(lambda g, x, n: x.__setitem__((slice(None), 2), g.beta(2, 5, n))),
        "additionality Beta(5,2), mostly high": alt(lambda g, x, n: x.__setitem__((slice(None), 2), g.beta(5, 2, n))),
        "realization uniform(0.05, 0.60)": alt(lambda g, x, n: x.__setitem__((slice(None), 0), g.uniform(0.05, 0.60, n))),
        # Independent of the EPE assumption: mode at the US operating share (13%), upper bound at
        # operating plus still-active (23%)
        "realization triangular(0.05, 0.13, 0.23), US queue only": alt(lambda g, x, n: x.__setitem__((slice(None), 0), g.triangular(0.05, 0.13, 0.23, n))),
    }
    rob = {}
    for name, sampler in variants.items():
        g = np.random.default_rng(SEED + 1)
        A2, B2 = sampler(g, N // 2), sampler(g, N // 2)
        s1, _ = sobol(emissions, A2, B2)
        E2, D2 = emissions(A2), demand(A2)
        rob[name] = {"S1_supply(a+EF)": round(float(s1[2] + s1[3]), 2),
                     "S1_demand(r+LF)": round(float(s1[0] + s1[1]), 2),
                     "E_median": round(float(np.median(E2)), 1),
                     "E_p5_p95": [round(float(v), 1) for v in np.percentile(E2, [5, 95])],
                     "D_median": round(float(np.median(D2)), 1),
                     "D_p5_p95": [round(float(v), 1) for v in np.percentile(D2, [5, 95])]}
    out["robustness"] = rob

    # Emission intensity of the data-centre load as a function of additionality
    grid = []
    for a in (0.0, 0.25, 0.5, 0.75, 1.0):
        sub = (1 - a) * A[:, 3]
        grid.append({"additionality": a, "intensity_median_t_per_MWh": round(float(np.median(sub)), 3),
                     "E_median_Mt": round(float(np.median(D * sub)), 2)})
    out["by_additionality"] = grid

    # Binned distribution of emissions for plotting
    edges = np.arange(0, 32, 2.0)
    counts, _ = np.histogram(np.clip(E, 0, edges[-1] - 1e-9), bins=edges)
    out["hist_emissions"] = {"edges": edges.tolist(), "density": (counts / counts.sum()).round(4).tolist()}

    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "monte_carlo_resultados.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    with open(os.path.join(here, "monte_carlo_sobol.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["output", "input", "S1", "ST"])
        for label in ("demand", "emissions"):
            for n in NAMES:
                w.writerow([label, n, out[f"sobol_{label}"][n]["S1"], out[f"sobol_{label}"][n]["ST"]])
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
