"""Fase 2 v2 (val): intervalos de confianza de los nueve contrastes de E95 y sensibilidad a la estructura de grupos.

No remalla: solo lee metricas/fase2_calibracion_val_v2.csv, metricas/fase2_val_v2_contrastes.csv y grupos/identidad.csv.
Para el análisis principal (válidas, media del log E95 entre semillas, tríos) y para "todas las terminadas":
  - mediana por grupo del cociente con IC 95 % por bootstrap de grupos de identidad (percentil, 10,000 réplicas,
    semilla SEMILLA): se remuestrean grupos completos con reemplazo y se recalcula la mediana de las medianas de grupo;
  - estimador de Hodges–Lehmann del log-cociente (mediana de las medias de Walsh de las medianas de grupo), convertido a
    cociente, con el IC 95 % exacto asociado a Wilcoxon de rangos con signo y, además, el IC bootstrap.
Comprueba que cociente, grupos, p exacto y p de Holm reproducen metricas/fase2_val_v2_contrastes.csv.
Sensibilidad: ORÁCULO/CURV a 10,000 caras sin el grupo de identidad más grande.

Escribe metricas/fase2_val_v2_contrastes_ic.csv, metricas/fase2_val_v2_grupos.csv y
metricas/fase2_val_v2_sensibilidad_grupo_grande.csv.
"""
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon
from statsmodels.stats.multitest import multipletests

from piloto.io_mallas import RAIZ

SEMILLA, REPLICAS = 20261127, 10000
MAPAS, PRES = ("UNI", "CURV", "ORACULO"), (2000, 5000, 10000)
CONTRASTES = (("CURV", "UNI"), ("ORACULO", "CURV"), ("ORACULO", "UNI"))

df = pd.read_csv(RAIZ / "metricas/fase2_calibracion_val_v2.csv")
gr = pd.read_csv(RAIZ / "grupos/identidad.csv", usecols=["id", "grupo", "particion"]).set_index("id")
assert (gr.loc[df["id"].unique(), "particion"] == "val").all()
df["terminada"] = df["fallo"].isna()
df["valida"] = df["valida"].astype("boolean").fillna(False).astype(bool) & df["terminada"]
df["L"] = np.log(df["e95"])


def medianas_grupo(d, B, a, b, excluir=()):
    t = d.groupby(["presupuesto", "id", "mapa"])["L"].mean().unstack("mapa").reindex(columns=MAPAS).dropna().loc[B]
    g = gr.loc[t.index, "grupo"].to_numpy()
    t = t[~np.isin(g, list(excluir))]
    return (t[a] - t[b]).groupby(gr.loc[t.index, "grupo"].to_numpy()).median(), len(t)


def hl(x):
    i, j = np.triu_indices(len(x))
    return np.sort((x[i] + x[j]) / 2)


def ic_hl_exacto(x, alfa=0.05):
    """IC distribucional exacto de Hodges–Lehmann: estadísticos de orden de las medias de Walsh."""
    n = len(x)
    M = n * (n + 1) // 2
    cnt = np.zeros(M + 1)
    cnt[0] = 1
    for r in range(1, n + 1):  # distribución nula de W+ por programación dinámica
        cnt[r:] = cnt[r:] + cnt[:-r].copy()
    cdf = np.cumsum(cnt) / cnt.sum()
    k = int(np.searchsorted(cdf, alfa / 2, side="right"))  # mayor k con P(W+ <= k-1) <= alfa/2
    w = hl(x)
    assert k >= 1
    return w[k - 1], w[M - k], 1 - 2 * cdf[k - 1]


def resumen(g, rng):
    x = g.to_numpy()
    n = len(x)
    idx = rng.integers(0, n, size=(REPLICAS, n))
    bm = np.median(x[idx], axis=1)
    bh = np.array([np.median(hl(x[i])) for i in idx])
    lo, hi, cob = ic_hl_exacto(x)
    e = np.exp
    return {"grupos": n, "mediana_cociente_grupo": e(np.median(x)), "ic95_boot_inf": e(np.quantile(bm, 0.025)), "ic95_boot_sup": e(np.quantile(bm, 0.975)),
            "hl_cociente": e(np.median(hl(x))), "hl_ic95_exacto_inf": e(lo), "hl_ic95_exacto_sup": e(hi), "hl_cobertura_exacta": cob,
            "hl_ic95_boot_inf": e(np.quantile(bh, 0.025)), "hl_ic95_boot_sup": e(np.quantile(bh, 0.975)),
            "p_wilcoxon_exacto": wilcoxon(x, method="exact").pvalue}


rng = np.random.default_rng(SEMILLA)
filas = []
for nombre, d in (("principal: válidas, media de semillas", df[df["valida"]]), ("a: todas las terminadas", df[df["terminada"]])):
    bloque = []
    for a, b in CONTRASTES:
        for B in PRES:
            g, piezas = medianas_grupo(d, B, a, b)
            bloque.append({"analisis": nombre, "presupuesto": B, "contraste": f"{a}/{b}", "piezas": piezas, **resumen(g, rng)})
    for f, ph in zip(bloque, multipletests([f["p_wilcoxon_exacto"] for f in bloque], method="holm")[1]):
        f["p_holm_9"] = ph
    filas += bloque
ic = pd.DataFrame(filas).assign(bootstrap_replicas=REPLICAS, bootstrap_semilla=SEMILLA)

ref = pd.read_csv(RAIZ / "metricas/fase2_val_v2_contrastes.csv")
m = ic.merge(ref, on=["analisis", "presupuesto", "contraste"], suffixes=("", "_ref"))
assert len(m) == 18
assert (m["grupos"] == m["grupos_ref"]).all() and (m["piezas"] == m["piezas_ref"]).all()
for c in ("mediana_cociente_grupo", "p_wilcoxon_exacto", "p_holm_9"):
    assert np.allclose(m[c], m[c + "_ref"], rtol=1e-10, atol=0), c
ic.to_csv(RAIZ / "metricas/fase2_val_v2_contrastes_ic.csv", index=False)

# Estructura de grupos en val
ids = pd.Index(df["id"].unique())
tam = gr.loc[ids, "grupo"].value_counts().rename_axis("grupo").reset_index(name="piezas")
tam.to_csv(RAIZ / "metricas/fase2_val_v2_grupos.csv", index=False)
grande = tam.iloc[0]["grupo"]
sens = []
for nombre, d in (("principal: válidas, media de semillas", df[df["valida"]]), ("a: todas las terminadas", df[df["terminada"]])):
    for excl, et in (((), "todos los grupos"), ((grande,), f"sin {grande} ({tam.iloc[0]['piezas']} piezas)")):
        g, piezas = medianas_grupo(d, 10000, "ORACULO", "CURV", excl)
        sens.append({"analisis": nombre, "conjunto": et, "presupuesto": 10000, "contraste": "ORACULO/CURV", "piezas": piezas,
                     **resumen(g, np.random.default_rng(SEMILLA)), "frac_grupos_a_menor": float((g < 0).mean())})
sens = pd.DataFrame(sens).assign(bootstrap_replicas=REPLICAS, bootstrap_semilla=SEMILLA)
sens.to_csv(RAIZ / "metricas/fase2_val_v2_sensibilidad_grupo_grande.csv", index=False)

pd.set_option("display.width", 300); pd.set_option("display.max_columns", 30)
print(ic.drop(columns=["bootstrap_replicas", "bootstrap_semilla"]).round(5).to_string(index=False))
print(tam.to_string(index=False)); print(len(tam), tam["piezas"].sum(), (tam["piezas"] == 1).sum(), tam["piezas"].max())
print(sens.drop(columns=["bootstrap_replicas", "bootstrap_semilla"]).round(6).to_string(index=False))
