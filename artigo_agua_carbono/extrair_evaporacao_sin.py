"""Rebuild evaporacao_sin_2001_2019.csv from the ANA spreadsheet.

Source: ANA (2021), "Evp Liquida - Vazao media anual por reservatorio - 2001-2019",
file evp_liquida_reservatorios_anualOK2.xlsx, SNIRH metadata record
c5b45a6e-69df-4a26-9dd9-846160b10e2a
(https://metadados.snirh.gov.br/geonetwork/srv/api/records/c5b45a6e-69df-4a26-9dd9-846160b10e2a).

Download the file into this folder and run:  python3 extrair_evaporacao_sin.py
The sheet with data has one row per reservoir, a column SIN_ONS ("sim" for reservoirs
of the National Interconnected System) and columns vz2001_m3s ... vz2019_m3s.
"""
import csv
import openpyxl

wb = openpyxl.load_workbook("evp_liquida_reservatorios_anualOK2.xlsx", read_only=True, data_only=True)
ws = next(s for s in wb.worksheets if any(c.value == "SIN_ONS" for c in next(s.iter_rows(max_row=1))))
rows = ws.iter_rows(values_only=True)
header = list(next(rows))
i_sin = header.index("SIN_ONS")
years = list(range(2001, 2020))
idx = {y: header.index(f"vz{y}_m3s") for y in years}
sin = {y: 0.0 for y in years}
tot = {y: 0.0 for y in years}
n_sin = 0
for r in rows:
    if r[0] is None:
        continue
    is_sin = str(r[i_sin]).strip().lower() == "sim"
    n_sin += is_sin
    for y in years:
        v = float(r[idx[y]] or 0)
        tot[y] += v
        if is_sin:
            sin[y] += v
with open("evaporacao_sin_2001_2019.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["ano", "evap_liquida_SIN_m3s", "evap_liquida_Brasil_m3s"])
    for y in years:
        w.writerow([y, round(sin[y], 1), round(tot[y], 1)])
print(f"{n_sin} SIN reservoirs; 2019: SIN {sin[2019]:.1f} m3/s, Brazil {tot[2019]:.1f} m3/s")
