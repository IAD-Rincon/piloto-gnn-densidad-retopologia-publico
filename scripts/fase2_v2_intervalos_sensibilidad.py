"""Fase 2 v2 (val): intervalos de confianza de los nueve contrastes de E95 en los ocho análisis (principal y siete de sensibilidad).

Extiende scripts/fase2_v2_intervalos.py, que solo los calcula para el análisis principal y para "a: todas las terminadas".
No remalla: solo lee metricas/fase2_calibracion_val_v2.csv, metricas/fase2_val_v2_contrastes.csv,
metricas/fase2_val_v2_contrastes_ic.csv, grupos/identidad.csv y config/fase2_v2.yaml.

Las definiciones de los ocho análisis son las de scripts/fase2_analisis_v2.py. Para cada análisis, contraste y presupuesto:
mediana por grupo del cociente con IC 95 % por bootstrap de grupos de identidad (percentil, 10,000 réplicas, semilla SEMILLA),
con el mismo generador y el mismo orden de extracción que scripts/fase2_v2_intervalos.py.

Comprobaciones (el script se detiene si alguna falla):
  - cociente, piezas, grupos, p exacto y p de Holm reproducen metricas/fase2_val_v2_contrastes.csv en las 72 filas;
  - los intervalos del análisis principal y de "a" reproducen metricas/fase2_val_v2_contrastes_ic.csv.

Uso: python fase2_v2_intervalos_sensibilidad.py RAIZ_DEL_REPOSITORIO SALIDA.csv
"""
import re
import sys

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

RAIZ, SALIDA = sys.argv[1].rstrip("/"), sys.argv[2]
SEMILLA, REPLICAS = 20261127, 10000
MAPAS, PRES = ("UNI", "CURV", "ORACULO"), (2000, 5000, 10000)
CONTRASTES = (("CURV", "UNI"), ("ORACULO", "CURV"), ("ORACULO", "UNI"))
UMBRAL_ANOMALA = 3.0

BETA = float(re.search(r"beta_caras:\s*([0-9.]+)", open(f"{RAIZ}/config/fase2_v2.yaml", encoding="utf8").read()).group(1))
df = pd.read_csv(f"{RAIZ}/metricas/fase2_calibracion_val_v2.csv")
gr = pd.read_csv(f"{RAIZ}/grupos/identidad.csv", usecols=["id", "grupo", "particion"]).set_index("id")
assert (gr.loc[df["id"].unique(), "particion"] == "val").all()      # solo partición de validación
df["terminada"] = df["fallo"].isna()
df["valida"] = df["valida"].astype("boolean").fillna(False).astype(bool) & df["terminada"]
df["dentro"] = df["dentro_tolerancia"].astype("boolean").fillna(False).astype(bool)
df["le"] = np.log(df["e95"])
df["le_aj"] = df["le"] + BETA * np.log(df["caras"] / df["presupuesto"])
_val = df[df["valida"]]
df["exceso"] = np.exp(_val["le"] - _val.groupby(["id", "mapa", "presupuesto"])["le"].transform("min")).reindex(df.index)
df["anomala"] = df["exceso"] > UMBRAL_ANOMALA

ANALISIS = [
    ("principal: válidas, media de semillas", df[df["valida"]], "le", "mean"),
    ("a: todas las terminadas", df[df["terminada"]], "le", "mean"),
    ("b: válidas y dentro de ±5 %", df[df["valida"] & df["dentro"]], "le", "mean"),
    (f"c: válidas, E95 ajustada a caras (beta = {BETA})", df[df["valida"]], "le_aj", "mean"),
    ("d: válidas, solo semilla 0", df[df["valida"] & (df["semilla"] == 0)], "le", "mean"),
    ("e (post hoc): válidas, mediana de semillas", df[df["valida"]], "le", "median"),
    ("f (post hoc): válidas, mejor semilla", df[df["valida"]], "le", "min"),
    ("g (post hoc): válidas sin corridas anómalas", df[df["valida"] & ~df["anomala"]], "le", "mean"),
]


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); m = len(p)
    a = np.minimum(1, np.maximum.accumulate((m - np.arange(m)) * p[o]))
    r = np.empty(m); r[o] = a
    return r


rng = np.random.default_rng(SEMILLA)
filas = []
for nombre, d, col, agg in ANALISIS:
    t = d.groupby(["presupuesto", "id", "mapa"])[col].agg(agg).unstack("mapa").reindex(columns=MAPAS).dropna()
    bloque = []
    for a, b in CONTRASTES:
        for B in PRES:
            w = t.loc[B]
            g = (w[a] - w[b]).groupby(gr.loc[w.index, "grupo"].to_numpy()).median()
            x = g.to_numpy(); n = len(x)
            idx = rng.integers(0, n, size=(REPLICAS, n))
            bm = np.median(x[idx], axis=1)
            bloque.append({"analisis": nombre, "presupuesto": B, "contraste": f"{a}/{b}", "piezas": len(w), "grupos": n,
                           "mediana_cociente_grupo": float(np.exp(np.median(x))),
                           "ic95_boot_inf": float(np.exp(np.quantile(bm, 0.025))), "ic95_boot_sup": float(np.exp(np.quantile(bm, 0.975))),
                           "p_wilcoxon_exacto": float(wilcoxon(x, method="exact").pvalue)})
    for f, ph in zip(bloque, holm([f["p_wilcoxon_exacto"] for f in bloque])):
        f["p_holm_9"] = float(ph)
    filas += bloque
ic = pd.DataFrame(filas).assign(bootstrap_replicas=REPLICAS, bootstrap_semilla=SEMILLA)

ref = pd.read_csv(f"{RAIZ}/metricas/fase2_val_v2_contrastes.csv")
m = ic.merge(ref, on=["analisis", "presupuesto", "contraste"], suffixes=("", "_ref"))
assert len(m) == 72, len(m)
assert (m["grupos"] == m["grupos_ref"]).all() and (m["piezas"] == m["piezas_ref"]).all()
for c in ("mediana_cociente_grupo", "p_wilcoxon_exacto", "p_holm_9"):
    assert np.allclose(m[c], m[c + "_ref"], rtol=1e-10, atol=0), c
ref_ic = pd.read_csv(f"{RAIZ}/metricas/fase2_val_v2_contrastes_ic.csv")
m2 = ic.merge(ref_ic, on=["analisis", "presupuesto", "contraste"], suffixes=("", "_ref"))
assert len(m2) == 18, len(m2)
for c in ("ic95_boot_inf", "ic95_boot_sup"):
    assert np.allclose(m2[c], m2[c + "_ref"], rtol=1e-10, atol=0), c
ic.to_csv(SALIDA, index=False)
print("72 filas reproducen fase2_val_v2_contrastes.csv; 18 intervalos reproducen fase2_val_v2_contrastes_ic.csv")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(ic[ic["contraste"] == "ORACULO/CURV"].drop(columns=["bootstrap_replicas", "bootstrap_semilla", "piezas"]).round(4).to_string(index=False))
