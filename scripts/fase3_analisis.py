"""Fase 3: línea base CURV, ANOVA de un factor + Tukey, supuestos, tamaños de efecto y congelado del mejor modelo.

Escribe metricas/fase3_estadistica.json, metricas/fase3_tukey.csv, metricas/fase3_resumen_arquitectura.csv,
metricas/fase3_linea_base_curv.csv, figuras y ejecuciones/congelado/.
"""
import json
import shutil

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pingouin as pg
import torch
import yaml
from scipy import stats
from statsmodels.stats.multicomp import pairwise_tukeyhsd

from piloto.io_mallas import RAIZ, cargar_yaml, sha256

CFG = cargar_yaml("config/fase3.yaml")
MET, FIG = RAIZ / "metricas", RAIZ / "analisis/figuras"
c = pd.read_csv(MET / "fase3_corridas.csv")
pp = pd.read_csv(MET / "fase3_por_pieza.csv")

# ---- línea base: Spearman de CURV contra la etiqueta, por pieza de val
d = torch.load(RAIZ / "derivados/gnn/dataset_train_val.pt", weights_only=False)
lb = pd.DataFrame([{"id": g["id"], "grupo": g["grupo"], "rho_curv": float(stats.spearmanr(g["curv"].numpy(), g["y"].numpy())[0])}
                   for g in d["grafos"] if g["particion"] == "val"])
lb.to_csv(MET / "fase3_linea_base_curv.csv", index=False)
rho_curv = float(lb["rho_curv"].mean())
rho_curv_grupo = float(lb.groupby("grupo")["rho_curv"].mean().mean())

# ---- resumen por arquitectura (unidad: corrida)
filas = []
for a, g in c.groupby("arquitectura"):
    m, s, n = g["rho_val"].mean(), g["rho_val"].std(ddof=1), len(g)
    h = stats.t.ppf(0.975, n - 1) * s / np.sqrt(n)
    filas.append({"arquitectura": a, "n": n, "rho_media": m, "rho_s": s, "rho_ic95_inf": m - h, "rho_ic95_sup": m + h,
                  "rho_min": g["rho_val"].min(), "rho_max": g["rho_val"].max(), "rho_por_grupo_media": g["rho_val_por_grupo"].mean(),
                  "mae_media": g["mae_val"].mean(), "mae_s": g["mae_val"].std(ddof=1), "pct_mapas_validos": g["pct_mapas_validos"].mean(),
                  "minutos_media": g["segundos_total"].mean() / 60, "minutos_max": g["segundos_total"].max() / 60,
                  "dif_vs_curv": m - rho_curv, "dif_vs_curv_ic95_inf": m - h - rho_curv, "dif_vs_curv_ic95_sup": m + h - rho_curv,
                  "lr": g["lr"].iloc[0], "ancho": g["ancho"].iloc[0], "parametros": g["parametros"].iloc[0]})
res = pd.DataFrame(filas).sort_values("rho_media", ascending=False)
res.to_csv(MET / "fase3_resumen_arquitectura.csv", index=False)

# ---- ANOVA de un factor sobre rho, supuestos y efectos
grupos = [g["rho_val"].to_numpy() for _, g in c.groupby("arquitectura")]
aov = pg.anova(data=c, dv="rho_val", between="arquitectura", detailed=True)
ss_b, ss_w = aov.loc[0, "SS"], aov.loc[1, "SS"]
df_b, df_w, ms_w = aov.loc[0, "DF"], aov.loc[1, "DF"], aov.loc[1, "MS"]
resid = c["rho_val"] - c.groupby("arquitectura")["rho_val"].transform("mean")
sw, lev, kw = stats.shapiro(resid), stats.levene(*grupos, center="median"), stats.kruskal(*grupos)
welch = pg.welch_anova(data=c, dv="rho_val", between="arquitectura")
tk = pairwise_tukeyhsd(c["rho_val"], c["arquitectura"], alpha=0.05)
tuk = pd.DataFrame(tk._results_table.data[1:], columns=tk._results_table.data[0])
tuk["d_cohen"] = tuk["meandiff"] / np.sqrt(ms_w)
tuk.to_csv(MET / "fase3_tukey.csv", index=False)
aov_mae = pg.anova(data=c, dv="mae_val", between="arquitectura", detailed=True)
mejor_arq = res.iloc[0]["arquitectura"]
mejor = c[c["arquitectura"] == mejor_arq].sort_values("rho_val", ascending=False).iloc[0]
# diferencia mejor GNN − CURV por pieza de val (misma pieza), con la corrida congelada
p_best = pp[pp["clave"] == mejor["clave"]].merge(lb, on=["id", "grupo"])
dg = (p_best["rho"] - p_best["rho_curv"]).groupby(p_best["grupo"]).mean()
est = {"linea_base_curv": {"rho_val_media_por_pieza": rho_curv, "rho_val_media_por_grupo": rho_curv_grupo, "n_piezas": len(lb),
                           "n_grupos": int(lb["grupo"].nunique())},
       "anova_rho": {"tabla": json.loads(aov.to_json(orient="records")), "eta2": float(ss_b / (ss_b + ss_w)),
                     "omega2": float((ss_b - df_b * ms_w) / (ss_b + ss_w + ms_w))},
       "anova_mae": json.loads(aov_mae.to_json(orient="records")),
       "normalidad_residuos_shapiro": {"W": float(sw.statistic), "p": float(sw.pvalue)},
       "homogeneidad_levene": {"W": float(lev.statistic), "p": float(lev.pvalue)},
       "welch_anova": json.loads(welch.to_json(orient="records")),
       "kruskal_wallis": {"H": float(kw.statistic), "p": float(kw.pvalue)},
       "mejor_arquitectura": mejor_arq, "corrida_congelada": mejor["clave"],
       "congelada_vs_curv_por_pieza": {"dif_media": float((p_best["rho"] - p_best["rho_curv"]).mean()),
                                        "frac_piezas_gnn_mayor": float((p_best["rho"] > p_best["rho_curv"]).mean()),
                                        "dif_media_por_grupo": float(dg.mean()), "frac_grupos_gnn_mayor": float((dg > 0).mean()),
                                        "wilcoxon_p_por_grupo": float(stats.wilcoxon(dg).pvalue), "n_grupos": int(len(dg))}}

# ---- congelar
cong = RAIZ / "ejecuciones/congelado"
cong.mkdir(parents=True, exist_ok=True)
shutil.copy(RAIZ / f"ejecuciones/fase3/pesos/{mejor['clave']}.pt", cong / "pesos.pt")
conf = {"arquitectura": mejor_arq, "clave_corrida": mejor["clave"], "semilla": int(mejor["semilla"]), "lr": float(mejor["lr"]),
        "ancho": int(mejor["ancho"]), "capas": CFG["capas"], "gat_cabezas": CFG["gat_cabezas"], "epoca": int(mejor["mejor_epoca"]),
        "rho_val": float(mejor["rho_val"]), "mae_val": float(mejor["mae_val"]), "caracteristicas": CFG["caracteristicas"],
        "normalizacion": d["norm"], "sha256_pesos": sha256(cong / "pesos.pt"),
        "criterio": "arquitectura de mayor rho medio en val; dentro de ella, la semilla de mayor rho en val"}
(cong / "config.yaml").write_text(yaml.safe_dump(conf, allow_unicode=True, sort_keys=False))
est["congelado"] = {k: conf[k] for k in ("arquitectura", "clave_corrida", "epoca", "rho_val", "mae_val", "sha256_pesos")}
(MET / "fase3_estadistica.json").write_text(json.dumps(est, indent=1, ensure_ascii=False))

# ---- figuras
orden = res["arquitectura"].tolist()
fig, ax = plt.subplots(1, 2, figsize=(10, 4))
for i, a in enumerate(orden):
    v = c[c["arquitectura"] == a]["rho_val"]
    ax[0].scatter(np.full(len(v), i) + np.linspace(-0.1, 0.1, len(v)), v, s=30, zorder=3)
    ax[0].hlines(v.mean(), i - 0.25, i + 0.25, color="k")
ax[0].axhline(rho_curv, color="C3", ls="--", lw=1, label=f"CURV ({rho_curv:.3f})")
ax[0].axhline(rho_curv + 0.10, color="C3", ls=":", lw=1, label="CURV + 0.10 (criterio)")
ax[0].set_xticks(range(len(orden)), orden)
ax[0].set(ylabel="ρ de Spearman en val (media por pieza)", title="Etapa A: 5 semillas por arquitectura")
ax[0].legend(fontsize=8)
h = pd.read_csv(MET / "fase3_historial.csv")
h = h[h["clave"].str.startswith("final_")]
h["arquitectura"] = h["clave"].str.split("_").str[1]
for a, g in h.groupby("arquitectura"):
    m = g.groupby("epoca")["rho_val"].mean()
    ax[1].plot(m.index, m.values, "o-", ms=3, label=a)
ax[1].axhline(rho_curv, color="C3", ls="--", lw=1)
ax[1].set(xlabel="época", ylabel="ρ en val (media de 5 semillas)", title="Curvas de validación")
ax[1].legend(fontsize=8)
fig.tight_layout()
fig.savefig(FIG / "fase3_rho_por_arquitectura.png", dpi=150)
fig, ax = plt.subplots(1, 2, figsize=(9, 3.8))
stats.probplot(resid, plot=ax[0])
ax[0].set_title("Residuos del ANOVA (Q-Q)")
ax[1].scatter(c.groupby("arquitectura")["rho_val"].transform("mean"), resid, s=20)
ax[1].axhline(0, color="k", lw=0.8)
ax[1].set(xlabel="media de la arquitectura", ylabel="residuo", title="Residuos vs. ajustados")
fig.tight_layout()
fig.savefig(FIG / "fase3_residuos.png", dpi=150)

pd.set_option("display.width", 250)
print(res.round(4).to_string(index=False))
print(aov.round(6).to_string(index=False))
print(tuk.round(4).to_string(index=False))
print(json.dumps({k: est[k] for k in ("linea_base_curv", "normalidad_residuos_shapiro", "homogeneidad_levene", "kruskal_wallis",
                                      "congelada_vs_curv_por_pieza", "congelado")}, indent=1, ensure_ascii=False))
print("eta2", est["anova_rho"]["eta2"], "omega2", est["anova_rho"]["omega2"])
print(welch.round(6).to_string(index=False))
