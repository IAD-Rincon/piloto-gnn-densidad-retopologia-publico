"""Figuras del reporte en escala de grises, estilo artículo."""
import json
import glob
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from scipy import stats

T = "../../tablas/"  # carpeta tablas/ del material del reporte
OUT = "figuras/"

for f in glob.glob("fuentes/texgyretermes-*.otf"):
    font_manager.fontManager.addfont(f)

plt.rcParams.update({
    "font.family": "TeX Gyre Termes",
    "mathtext.fontset": "stix",
    "font.size": 9,
    "axes.labelsize": 9,
    "axes.titlesize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "xtick.major.size": 3,
    "ytick.major.size": 3,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "lines.linewidth": 0.9,
    "legend.frameon": False,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.02,
    "pdf.fonttype": 3,
})
K, G1, G2, G3 = "0.0", "0.35", "0.55", "0.75"
W1, W2 = 3.35, 6.9  # una y dos columnas (pulgadas)


def panel(ax, letra):
    ax.set_title(f"({letra})", loc="left", fontsize=9, fontweight="bold", pad=4)


MALLAS = [("esfera", "o", "Esfera"), ("toro", "s", "Toro"), ("blob", "^", "Forma irregular")]
ESTILO = {"esfera": dict(mfc="none", mec=K), "toro": dict(mfc=G2, mec=K), "blob": dict(mfc=K, mec=K)}

# ---------------- Figura: calibración ----------------
cal = pd.read_csv(T + "fase0_calibracion.csv")
reg = json.load(open(T + "fase0_calibracion_regresion.json"))
fig, (a, b) = plt.subplots(1, 2, figsize=(W2, 2.5))
x = np.linspace(0, 0.0105, 10)
a.plot(x * 1e3, x * 1e3, color=G2, lw=0.8, ls="--", label="Identidad", zorder=1)
for m, mk, nom in MALLAS:
    d = cal[cal.malla == m].groupby("d").e95.mean()
    a.plot(d.index * 1e3, d.values * 1e3, mk, ms=(7 if m == "esfera" else 4.2), mew=0.7, ls="none", label=nom, **ESTILO[m], zorder=3)
a.set_xlabel(r"Desplazamiento aplicado $d$ ($\times 10^{-3}$ diagonal)")
a.set_ylabel(r"E95 medido ($\times 10^{-3}$ diagonal)")
a.legend(loc="upper left")
a.set_xlim(-0.3, 10.6); a.set_ylim(-0.3, 10.6)
panel(a, "a")
for m, mk, nom in MALLAS:
    s = cal[cal.malla == m]
    jit = {"esfera": -0.12, "toro": 0.0, "blob": 0.12}[m]
    b.plot(s.d * 1e3 + jit, s.residuo * 1e6, mk, ms=3.6, mew=0.6, ls="none", **ESTILO[m])
b.axhline(0, color=G2, lw=0.6)
b.set_xlabel(r"Desplazamiento aplicado $d$ ($\times 10^{-3}$ diagonal)")
b.set_ylabel(r"Residuo del ajuste global ($\times 10^{-6}$)")
panel(b, "b")
plt.tight_layout(w_pad=2.5)
plt.savefig(OUT + "calibracion.pdf"); plt.close()

# ---------------- Figura: repetibilidad ----------------
rep = pd.read_csv(T + "fase0_sesgo_n.csv")
fig, (a, b) = plt.subplots(1, 2, figsize=(W2, 2.4))
for m, mk, nom in MALLAS:
    s = rep[rep.malla == m].sort_values("n_muestras")
    a.plot(s.n_muestras, s.e95_cv_pct, marker=mk, ms=4, mew=0.6, color=K, label=nom, **ESTILO[m])
    s2 = s[s.n_muestras < 500000]
    b.plot(s2.n_muestras, s2.sesgo_rel_pct, marker=mk, ms=4, mew=0.6, color=K, label=nom, **ESTILO[m])
for ax in (a, b):
    ax.set_xscale("log")
    ax.set_xticks([1e4, 5e4, 1e5, 5e5]); ax.set_xticklabels(["10k", "50k", "100k", "500k"])
    ax.axvline(1e5, color=G3, lw=0.6, ls=":", zorder=0)
    ax.set_xlabel("Muestras por dirección, $N$")
a.axhline(1.0, color=G2, lw=0.7, ls="--")
a.text(5.2e5, 1.02, "criterio (1 %)", ha="right", va="bottom", fontsize=7.5, color=G1)
a.set_ylabel("Coeficiente de variación de E95 (%)")
a.set_ylim(0, 1.15)
a.legend(loc="upper right", bbox_to_anchor=(1.0, 0.86))
panel(a, "a")
b.axhline(0, color=G2, lw=0.6)
b.set_ylabel("Sesgo de la media frente a $N$ = 500k (%)")
b.set_xlim(7e3, 1.5e5); b.set_xticks([1e4, 5e4, 1e5]); b.set_xticklabels(["10k", "50k", "100k"])
panel(b, "b")
plt.tight_layout(w_pad=2.5)
plt.savefig(OUT + "repetibilidad.pdf"); plt.close()

# ---------------- Figura: reproducibilidad ----------------
rp = pd.read_csv(T + "fase0_reproducibilidad.csv")
fig, (a, b) = plt.subplots(1, 2, figsize=(W2, 2.4), gridspec_kw={"width_ratios": [1, 1.15]})
desp = rp[~rp.par.str.contains("qem")]
qem = rp[rp.par.str.contains("qem")]
lim = [3e-4, 1.5e-2]
a.plot(lim, lim, color=G2, lw=0.8, ls="--", zorder=1)
a.plot(desp.e95_pymeshlab, desp.e95_propio, "o", ms=3.8, mfc="white", mec=K, mew=0.6, label="Desplazamiento")
a.plot(qem.e95_pymeshlab, qem.e95_propio, "s", ms=3.8, mfc=K, mec=K, label="Decimación QEM")
a.set_xscale("log"); a.set_yscale("log"); a.set_xlim(lim); a.set_ylim(lim)
a.set_xlabel("p95 de pymeshlab"); a.set_ylabel("E95 propio")
a.legend(loc="upper left")
panel(a, "a")
cols = [("dif_rel_e95_pct", "E95"), ("dif_rel_chamfer_pct", "Chamfer"), ("dif_rel_max_pct", "Máximo\n(Hausdorff)")]
rng = np.random.default_rng(1)
for i, (c, nom) in enumerate(cols):
    y = rp[c].values
    xj = i + rng.uniform(-0.12, 0.12, len(y))
    isq = rp.par.str.contains("qem").values
    b.plot(xj[~isq], y[~isq], "o", ms=3.4, mfc="white", mec=K, mew=0.6)
    b.plot(xj[isq], y[isq], "s", ms=3.4, mfc=K, mec=K)
b.axhline(0, color=G2, lw=0.6)
b.set_xticks(range(3)); b.set_xticklabels([n for _, n in cols])
b.set_xlim(-0.5, 2.5)
b.set_ylabel("Diferencia relativa propio − pymeshlab (%)")
panel(b, "b")
plt.tight_layout(w_pad=2.5)
plt.savefig(OUT + "reproducibilidad.pdf"); plt.close()

# ---------------- Figura: Fase 2, mapas ----------------
c2 = pd.read_csv(T + "fase2_calibracion_val_resumen.csv")
ct = pd.read_csv(T + "fase2_val_contrastes_e95.csv")
fig, (a, b) = plt.subplots(1, 2, figsize=(W2, 2.5))
MAPAS = [("UNI", "o", dict(mfc="white", mec=K), "-", "UNI"),
         ("CURV", "s", dict(mfc=K, mec=K), "-", "CURV"),
         ("ORACULO", "^", dict(mfc=G2, mec=K), "--", "ORÁCULO")]
for m, mk, st, ls, nom in MAPAS:
    s = c2[c2.mapa == m].sort_values("presupuesto")
    a.plot(s.presupuesto, s.e95_mediana * 1e3, marker=mk, ms=4.2, mew=0.6, color=K, ls=ls, label=nom, **st)
a.set_xscale("log"); a.set_yscale("log")
a.set_xticks([2000, 5000, 10000]); a.set_xticklabels(["2 000", "5 000", "10 000"])
a.minorticks_off()
a.set_yticks([0.5, 1, 2, 3]); a.set_yticklabels(["0.5", "1", "2", "3"])
a.set_xlabel("Presupuesto (quads)")
a.set_ylabel(r"E95 mediano ($\times 10^{-3}$ diagonal)")
a.legend(loc="upper right")
panel(a, "a")
CONTR = [("CURV vs UNI", "s", dict(mfc=K, mec=K), "CURV / UNI"),
         ("ORACULO vs UNI", "o", dict(mfc="white", mec=K), "ORÁCULO / UNI"),
         ("ORACULO vs CURV", "^", dict(mfc=G2, mec=K), "ORÁCULO / CURV")]
off = {"CURV vs UNI": -0.18, "ORACULO vs UNI": 0.0, "ORACULO vs CURV": 0.18}
pres = [2000, 5000, 10000]
for nombre, mk, st, et in CONTR:
    s = ct[ct.contraste == nombre].set_index("presupuesto").loc[pres]
    xs = np.arange(3) + off[nombre]
    b.plot(xs, s.mediana_cociente_por_grupo, mk, ms=4.6, mew=0.6, ls="none", label=et, **st)
    for xi, (r, pv) in zip(xs, zip(s.mediana_cociente_por_grupo, s.wilcoxon_p_por_grupo)):
        if pv < 0.05:
            b.text(xi, r + (0.035 if r > 1 else -0.035), "*", ha="center", va="bottom" if r > 1 else "top", fontsize=9)
b.axhline(1, color=G2, lw=0.7, ls="--")
b.set_xticks(range(3)); b.set_xticklabels(["2 000", "5 000", "10 000"])
b.set_xlim(-0.5, 2.5); b.set_ylim(0.55, 1.6)
b.set_xlabel("Presupuesto (quads)")
b.set_ylabel("Cociente de E95, mediana por grupo")
b.legend(loc="upper left", ncol=1)
panel(b, "b")
plt.tight_layout(w_pad=2.5)
plt.savefig(OUT + "fase2_mapas.pdf"); plt.close()

# ---------------- Figura: Etapa A ----------------
co = pd.read_csv(T + "fase3_corridas.csv")
co = co[co.etapa == "final"]
orden = [("MLP", "MLP"), ("GCN", "GCN"), ("SAGE", "GraphSAGE"), ("GAT", "GAT")]
curv = pd.read_csv(T + "fase3_linea_base_curv.csv").rho_curv.mean()
fig, (a, b, c) = plt.subplots(1, 3, figsize=(W2, 2.4), gridspec_kw={"width_ratios": [1.5, 1, 1]})
rng = np.random.default_rng(3)
for i, (k, nom) in enumerate(orden):
    y = co[co.arquitectura == k].rho_val.values
    a.plot(i + rng.uniform(-0.11, 0.11, len(y)), y, "o", ms=3.4, mfc="white", mec=K, mew=0.6)
    m = y.mean(); se = y.std(ddof=1) / np.sqrt(len(y)); t = stats.t.ppf(0.975, len(y) - 1)
    a.plot([i - 0.25, i + 0.25], [m, m], color=K, lw=1.2)
a.axhline(curv, color=K, lw=0.7, ls="--")
a.axhline(curv + 0.10, color=G2, lw=0.7, ls=":")
a.text(-0.45, curv + 0.004, f"CURV ({curv:.3f})", fontsize=7.5, va="bottom")
a.text(-0.45, curv + 0.104, "CURV + 0.10 (criterio)", fontsize=7.5, va="bottom", color=G1)
a.set_xticks(range(4)); a.set_xticklabels([n for _, n in orden])
a.set_xlim(-0.55, 3.5); a.set_ylim(0.39, 0.67)
a.set_ylabel(r"$\rho$ de Spearman en validación")
panel(a, "a")
# residuos
co["media"] = co.groupby("arquitectura").rho_val.transform("mean")
res = (co.rho_val - co.media).values
(osm, osr), (sl, ic, _) = stats.probplot(res, dist="norm")
b.plot(osm, osr * 1e3, "o", ms=3.2, mfc="white", mec=K, mew=0.6)
b.plot(osm, (sl * osm + ic) * 1e3, color=G1, lw=0.8)
b.set_xlabel("Cuantiles teóricos (normal)")
b.set_ylabel(r"Residuos ($\times 10^{-3}$)")
panel(b, "b")
c.plot(co.media, res * 1e3, "o", ms=3.2, mfc="white", mec=K, mew=0.6)
c.axhline(0, color=G2, lw=0.6)
c.set_xlabel(r"Media de la arquitectura ($\rho$)")
c.set_ylabel(r"Residuos ($\times 10^{-3}$)")
panel(c, "c")
plt.tight_layout(w_pad=1.8)
plt.savefig(OUT + "etapaA.pdf"); plt.close()

# ---------------- Figura: búsqueda de hiperparámetros ----------------
bq = pd.read_csv(T + "fase3_busqueda.csv")
fig, ax = plt.subplots(figsize=(W1, 2.3))
mk = {"MLP": ("o", "white"), "GCN": ("s", "white"), "SAGE": ("^", G2), "GAT": ("D", K)}
nombres = {"MLP": "MLP", "GCN": "GCN", "SAGE": "GraphSAGE", "GAT": "GAT"}
etq = ["lr 0.001\nancho 64", "lr 0.001\nancho 128", "lr 0.003\nancho 64", "lr 0.003\nancho 128"]
for k in ["MLP", "GCN", "SAGE", "GAT"]:
    s = bq[bq.arquitectura == k].sort_values(["lr", "ancho"])
    ax.plot(range(4), s.rho_val, marker=mk[k][0], ms=3.8, mfc=mk[k][1], mec=K, color=K, lw=0.7, label=nombres[k])
ax.set_xticks(range(4)); ax.set_xticklabels(etq, fontsize=7)
ax.set_ylabel(r"$\rho$ en validación (40 épocas)")
ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5))
plt.tight_layout()
plt.savefig(OUT + "busqueda.pdf"); plt.close()
print("ok")
