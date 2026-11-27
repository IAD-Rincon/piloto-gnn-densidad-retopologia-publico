"""Fase 2, repetición corregida (val): análisis de metricas/fase2_calibracion_val_v2.csv.

Reglas fijadas antes de ver los resultados (2026-11-25):
  - Unidad por pieza × mapa × presupuesto: media del log E95 sobre las semillas usables.
  - Principal: usables = corridas terminadas con malla válida. Emparejamiento por tríos (los tres mapas con ≥ 1 semilla usable).
  - Contraste: log-cociente por pieza → mediana por grupo de identidad → Wilcoxon exacto bilateral → Holm sobre los 9.
  - Sensibilidades: (a) todas las terminadas; (b) válidas y dentro de ±5 %; (c) principal con E95 ajustada al
    presupuesto exacto, E95 · (caras / presupuesto)^beta; (d) solo semilla 0 (comparable con la corrida original).
Añadidas después de ver los resultados (post hoc, 2026-11-25), porque entre semillas aparecieron mallas válidas con E95
varias veces mayor que la mejor semilla de la misma condición (el remallador deja zonas del original sin cubrir):
  (e) mediana de semillas en vez de media; (f) mejor semilla (mínimo); (g) principal sin las corridas anómalas,
  definidas como E95 > 3 × la E95 mínima entre las semillas válidas de la misma pieza × mapa × presupuesto.
Uso: python scripts/fase2_analisis_v2.py [ruta_csv_o_jsonl]
"""
import json
import sys

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon
from statsmodels.stats.multitest import multipletests

from piloto.io_mallas import RAIZ, cargar_yaml

V2 = cargar_yaml("config/fase2_v2.yaml")
BETA = V2["analisis"]["beta_caras"]
MAPAS, PRES = ("UNI", "CURV", "ORACULO"), (2000, 5000, 10000)
CONTRASTES = (("CURV", "UNI"), ("ORACULO", "CURV"), ("ORACULO", "UNI"))

ruta = sys.argv[1] if len(sys.argv) > 1 else str(RAIZ / "metricas/fase2_calibracion_val_v2.csv")
parcial = ruta.endswith(".jsonl")
df = pd.DataFrame([json.loads(l) for l in open(ruta)]) if parcial else pd.read_csv(ruta)
if "fallo" not in df:
    df["fallo"] = np.nan
grupos = pd.read_csv(RAIZ / "grupos/identidad.csv", usecols=["id", "grupo", "particion"]).set_index("id")
assert (grupos.loc[df["id"].unique(), "particion"] == "val").all()
df["grupo"] = df["id"].map(grupos["grupo"])
df["terminada"] = df["fallo"].isna()
df["valida"] = df["valida"].astype("boolean").fillna(False).astype(bool) & df["terminada"]
df["dentro"] = df["dentro_tolerancia"].astype("boolean").fillna(False).astype(bool)
df["le"] = np.log(df["e95"])
df["le_aj"] = df["le"] + BETA * np.log(df["caras"] / df["presupuesto"])


def por_pieza(d, col="le", agg="mean"):
    return d.groupby(["presupuesto", "id", "mapa"])[col].agg(agg).unstack("mapa").reindex(columns=MAPAS)


def contrastes(d, nombre, col="le", agg="mean"):
    t = por_pieza(d, col, agg).dropna()
    filas = []
    for a, b in CONTRASTES:
        for B in PRES:
            if B not in t.index.get_level_values(0):
                continue
            w = t.loc[B]
            g = (w[a] - w[b]).groupby(grupos.loc[w.index, "grupo"].to_numpy()).median()
            p = wilcoxon(g.to_numpy(), method="exact").pvalue if len(g) >= 6 else np.nan
            filas.append({"analisis": nombre, "presupuesto": B, "contraste": f"{a}/{b}", "piezas": len(w), "grupos": len(g),
                          "mediana_cociente_grupo": float(np.exp(g.median())), "frac_grupos_a_menor": float((g < 0).mean()),
                          "mediana_cociente_pieza": float(np.exp((w[a] - w[b]).median())), "p_wilcoxon_exacto": float(p)})
    r = pd.DataFrame(filas)
    if len(r) and r["p_wilcoxon_exacto"].notna().all():
        r["p_holm_9"] = multipletests(r["p_wilcoxon_exacto"], method="holm")[1]
    return r


term = df[df["terminada"]]
UMBRAL_ANOMALA = 3.0
_val = df[df["valida"]]
df["exceso"] = np.exp(_val["le"] - _val.groupby(["id", "mapa", "presupuesto"])["le"].transform("min")).reindex(df.index)
df["anomala"] = df["exceso"] > UMBRAL_ANOMALA
res = pd.concat([contrastes(df[df["valida"]], "principal: válidas, media de semillas"),
                 contrastes(term, "a: todas las terminadas"),
                 contrastes(df[df["valida"] & df["dentro"]], "b: válidas y dentro de ±5 %"),
                 contrastes(df[df["valida"]], f"c: válidas, E95 ajustada a caras (beta = {BETA})", "le_aj"),
                 contrastes(df[df["valida"] & (df["semilla"] == 0)], "d: válidas, solo semilla 0"),
                 contrastes(df[df["valida"]], "e (post hoc): válidas, mediana de semillas", agg="median"),
                 contrastes(df[df["valida"]], "f (post hoc): válidas, mejor semilla", agg="min"),
                 contrastes(df[df["valida"] & ~df["anomala"]], "g (post hoc): válidas sin corridas anómalas")], ignore_index=True)

# Tabla descriptiva por mapa × presupuesto
desc = []
for m in MAPAS:
    for B in PRES:
        d = df[(df["mapa"] == m) & (df["presupuesto"] == B)]
        t = d[d["terminada"]]
        pp = np.exp(d[d["valida"]].groupby("id")["le"].mean())
        desc.append({"mapa": m, "presupuesto": B, "corridas": len(d), "terminadas": len(t), "no_validas": int((~t["valida"]).sum()),
                     "pct_dentro_5": 100 * t["dentro"].mean(), "err_abs_mediana": t["error_presupuesto"].abs().median(),
                     "err_medio": t["error_presupuesto"].mean(), "iter_media": t["iteraciones"].mean(),
                     "anomalas": int(d["anomala"].sum()), "pct_anomalas_de_validas": 100 * d.loc[d["valida"], "anomala"].mean(),
                     "pct_validas_e95_mayor_1pct_diag": 100 * (d.loc[d["valida"], "e95"] > 0.01).mean(),
                     "piezas_con_valida": len(pp), "e95_mediana": pp.median(), "e95_q25": pp.quantile(0.25), "e95_q75": pp.quantile(0.75)})
desc = pd.DataFrame(desc)

# Ruido del remallador: desviación del log E95 entre semillas de la misma condición (válidas, ≥ 2 semillas)
v = df[df["valida"]]
sd = v.groupby(["mapa", "presupuesto", "id"])["le"].agg(["std", "count"]).query("count >= 2")
ruido = sd.groupby(["mapa", "presupuesto"])["std"].agg(sd_log_mediana="median", sd_log_q90=lambda x: x.quantile(0.9), condiciones="size").reset_index()
ruido["cv_aprox_pct"] = 100 * ruido["sd_log_mediana"]
sd_sin = v[~v["anomala"]].groupby(["mapa", "presupuesto", "id"])["le"].agg(["std", "count"]).query("count >= 2")
ruido = ruido.merge(sd_sin.groupby(["mapa", "presupuesto"])["std"].median().rename("sd_log_mediana_sin_anomalas").reset_index())
# ruido del cociente por pieza con una sola semilla frente al efecto entre mapas
par = []
for a, b in CONTRASTES:
    for B in PRES:
        x = v[v["presupuesto"] == B].pivot_table(index=["id", "semilla"], columns="mapa", values="le")
        lr = (x[a] - x[b]).dropna()
        s = lr.groupby("id").agg(["std", "mean", "count"]).query("count >= 2")
        gg = lr.groupby("id")
        signo = (gg.min() * gg.max() < 0)[gg.size() > 1]
        par.append({"contraste": f"{a}/{b}", "presupuesto": B, "piezas": len(s), "sd_semilla_log_cociente": s["std"].median(),
                    "sd_entre_piezas_log_cociente": s["mean"].std(), "pct_piezas_cambia_signo": 100 * signo.mean()})
par = pd.DataFrame(par)

if not parcial:
    res.to_csv(RAIZ / "metricas/fase2_val_v2_contrastes.csv", index=False)
    desc.to_csv(RAIZ / "metricas/fase2_val_v2_descriptiva.csv", index=False)
    ruido.to_csv(RAIZ / "metricas/fase2_val_v2_ruido_semilla.csv", index=False)
    par.to_csv(RAIZ / "metricas/fase2_val_v2_ruido_cociente.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(len(df), "corridas;", int((~df["terminada"]).sum()), "fallos;", int((df["terminada"] & ~df["valida"]).sum()), "no válidas")
print(df.loc[~df["terminada"], "fallo"].astype(str).str[:70].value_counts().to_string())
for t in (res, desc, ruido, par):
    print(t.round(5).to_string(index=False))
