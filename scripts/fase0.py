"""Fase 0: instrumentos y calibración.

Uso: python scripts/fase0.py [mallas|calibracion|repetibilidad|reproducibilidad|humo|todo]
Lee config/fase0.yaml. Escribe CSV en metricas/, figuras en analisis/figuras/ y
resúmenes JSON en metricas/. No interpreta resultados.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

from piloto import metricas as M
from piloto.io_mallas import RAIZ, cargar_malla, cargar_yaml, guardar_ply, rel, sha256
from piloto.mallas_prueba import blob, decimar_qem, desplazar_normal, esfera, toro
from piloto.remallado import remallar

CFG = cargar_yaml("config/fase0.yaml")
DIR_MALLAS = RAIZ / CFG["mallas_prueba"]["dir"]
MET = RAIZ / "metricas"
FIG = RAIZ / "analisis" / "figuras"
NOMBRES = ["esfera", "toro", "blob"]


def _guardar_json(nombre, obj):
    (MET / nombre).write_text(json.dumps(obj, indent=2, ensure_ascii=False))


def _mallas():
    return {n: cargar_malla(DIR_MALLAS / f"{n}.ply") for n in NOMBRES}


# ------------------------------------------------------------------ mallas
def paso_mallas():
    c = CFG["mallas_prueba"]
    gen = {"esfera": esfera(**c["esfera"]), "toro": toro(**c["toro"]), "blob": blob(**c["blob"])}
    frac = CFG["repetibilidad"]["fraccion_caras_decimada"]
    filas = []
    for n, (V, F) in gen.items():
        ruta = DIR_MALLAS / f"{n}.ply"
        guardar_ply(ruta, V, F)
        Vd, Fd = decimar_qem(V, F, int(round(frac * len(F))))
        ruta_d = DIR_MALLAS / f"{n}_qem.ply"
        guardar_ply(ruta_d, Vd, Fd)
        for etiqueta, r, (v, f) in ((n, ruta, (V, F)), (f"{n}_qem", ruta_d, (Vd, Fd))):
            filas.append({"malla": etiqueta, "ruta": rel(r), "vertices": len(v), "caras": len(f),
                          "diagonal": M.diagonal_caja(v), **M.validez_topologica(v, f), "sha256": sha256(r)})
    pd.DataFrame(filas).to_csv(MET / "fase0_mallas_prueba.csv", index=False)
    print(pd.DataFrame(filas)[["malla", "vertices", "caras", "diagonal", "valida"]])


# ------------------------------------------------------------------ calibración
def _ols(x, y):
    r = sm.OLS(y, sm.add_constant(x)).fit()
    ic = r.conf_int(0.05)
    return {"pendiente": r.params[1], "intercepto": r.params[0], "r2": r.rsquared,
            "ee_pendiente": r.bse[1], "ee_intercepto": r.bse[0],
            "ic95_pendiente": list(ic[1]), "ic95_intercepto": list(ic[0]),
            "ee_residual": float(np.sqrt(r.scale)), "n": int(r.nobs)}, r.resid


def paso_calibracion():
    c = CFG["calibracion"]
    filas = []
    for n, (V, F) in _mallas().items():
        diag = M.diagonal_caja(V)
        for d in c["d_fracciones"]:
            Vd = desplazar_normal(V, F, d * diag)
            for s in c["semillas"]:
                r = M.fidelidad(V, F, Vd, F, diag, c["n_muestras"], s)
                filas.append({"malla": n, "d": d, "semilla": s, "n_muestras": c["n_muestras"], **r})
    df = pd.DataFrame(filas)
    reg, resid = _ols(df["d"].to_numpy(), df["e95"].to_numpy())
    df["residuo"] = resid
    df.to_csv(MET / "fase0_calibracion.csv", index=False)
    por_malla = {n: _ols(g["d"].to_numpy(), g["e95"].to_numpy())[0] for n, g in df.groupby("malla")}
    _guardar_json("fase0_calibracion_regresion.json", {"global": reg, "por_malla": por_malla})

    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    for n, g in df.groupby("malla"):
        ax[0].scatter(g["d"], g["e95"], s=18, label=n, alpha=0.8)
        ax[1].scatter(g["d"], g["residuo"], s=18, label=n, alpha=0.8)
    x = np.array([0, max(c["d_fracciones"])])
    ax[0].plot(x, reg["intercepto"] + reg["pendiente"] * x, "k-", lw=1, label="ajuste")
    ax[0].plot(x, x, "k:", lw=1, label="identidad")
    ax[0].set(xlabel="d conocido (fracción de la diagonal)", ylabel="E95 medido", title="Calibración de E95")
    ax[1].axhline(0, color="k", lw=0.8)
    ax[1].set(xlabel="d conocido (fracción de la diagonal)", ylabel="residuo", title="Residuos")
    ax[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "fase0_calibracion.png", dpi=150)
    print(json.dumps(reg, indent=2))


# ------------------------------------------------------------------ repetibilidad
def paso_repetibilidad():
    c = CFG["repetibilidad"]
    mallas = _mallas()
    filas = []
    for n in NOMBRES:
        V, F = mallas[n]
        Vd, Fd = cargar_malla(DIR_MALLAS / f"{n}_qem.ply")
        diag = M.diagonal_caja(V)
        for N in c["n_muestras"]:
            for s in c["semillas"]:
                t0 = time.perf_counter()
                r = M.fidelidad(V, F, Vd, Fd, diag, N, s)
                filas.append({"malla": n, "n_muestras": N, "semilla": s, "e95": r["e95"],
                              "chamfer": r["chamfer"], "segundos": time.perf_counter() - t0})
    df = pd.DataFrame(filas)
    df.to_csv(MET / "fase0_repetibilidad.csv", index=False)
    res = (df.groupby(["malla", "n_muestras"])
             .agg(e95_media=("e95", "mean"), e95_s=("e95", lambda x: x.std(ddof=1)),
                  chamfer_media=("chamfer", "mean"), chamfer_s=("chamfer", lambda x: x.std(ddof=1)),
                  segundos_media=("segundos", "mean"), n=("e95", "size")).reset_index())
    res["e95_cv_pct"] = 100 * res["e95_s"] / res["e95_media"]
    res["chamfer_cv_pct"] = 100 * res["chamfer_s"] / res["chamfer_media"]
    res.to_csv(MET / "fase0_repetibilidad_resumen.csv", index=False)
    peor = res.groupby("n_muestras").agg(cv_max_pct=("e95_cv_pct", "max"),
                                         segundos_media=("segundos_media", "mean")).reset_index()
    cumple = peor[peor["cv_max_pct"] < c["criterio_cv_pct"]]
    sel = {"criterio": f"mínimo N con CV(E95) < {c['criterio_cv_pct']} % en los 3 modelos",
           "n_seleccionado": int(cumple["n_muestras"].min()) if len(cumple) else None,
           "cv_max_por_n": peor.to_dict(orient="records")}
    _guardar_json("fase0_repetibilidad_seleccion.json", sel)

    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    for n, g in res.groupby("malla"):
        ax[0].plot(g["n_muestras"], g["e95_cv_pct"], "o-", label=n)
        ax[1].plot(g["n_muestras"], g["segundos_media"], "o-", label=n)
    ax[0].axhline(c["criterio_cv_pct"], color="k", ls=":", lw=1)
    ax[0].set(xscale="log", yscale="log", xlabel="N de muestras por dirección", ylabel="CV de E95 (%)",
              title="Repetibilidad (10 semillas)")
    ax[1].set(xscale="log", yscale="log", xlabel="N de muestras por dirección", ylabel="segundos por evaluación",
              title="Tiempo")
    ax[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "fase0_repetibilidad.png", dpi=150)
    print(res.to_string(index=False))
    print(json.dumps(sel, indent=2, ensure_ascii=False))


# ------------------------------------------------------------------ reproducibilidad
def _hausdorff_pymeshlab(VA, FA, VB, FB, n):
    """Distancias por muestra de A hacia B con el filtro Hausdorff de pymeshlab."""
    import pymeshlab

    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(vertex_matrix=VA, face_matrix=FA.astype(np.int32)))
    ms.add_mesh(pymeshlab.Mesh(vertex_matrix=VB, face_matrix=FB.astype(np.int32)))
    res = ms.get_hausdorff_distance(sampledmesh=0, targetmesh=1, savesample=True, samplevert=False,
                                    sampleedge=False, samplefauxedge=False, sampleface=True,
                                    samplenum=int(n), maxdist=pymeshlab.PercentageValue(50))
    d = np.asarray(ms.mesh(2).vertex_scalar_array())  # capa "Hausdorff Sample Point"
    return res, d


def paso_reproducibilidad():
    c = CFG["reproducibilidad"]
    N, s = c["n_muestras"], c["semilla"]
    pares = []
    for n, (V, F) in _mallas().items():
        diag = M.diagonal_caja(V)
        for d in CFG["calibracion"]["d_fracciones"]:
            if d > 0:
                pares.append((f"{n}_d{d}", V, F, desplazar_normal(V, F, d * diag), F, diag))
        Vd, Fd = cargar_malla(DIR_MALLAS / f"{n}_qem.ply")
        pares.append((f"{n}_qem", V, F, Vd, Fd, diag))
    filas = []
    for nombre, VA, FA, VB, FB, diag in pares:
        prop = M.fidelidad(VA, FA, VB, FB, diag, N, s)
        r_ab, d_ab = _hausdorff_pymeshlab(VA, FA, VB, FB, N)
        r_ba, d_ba = _hausdorff_pymeshlab(VB, FB, VA, FA, N)
        filas.append({
            "par": nombre, "n_muestras": N,
            "e95_propio": prop["e95"],
            "e95_pymeshlab": max(np.percentile(d_ab, 95), np.percentile(d_ba, 95)) / diag,
            "chamfer_propio": prop["chamfer"],
            "chamfer_pymeshlab": 0.5 * (r_ab["mean"] + r_ba["mean"]) / diag,
            "max_propio": max(prop["max_ab"], prop["max_ba"]),
            "hausdorff_pymeshlab": max(r_ab["max"], r_ba["max"]) / diag,
            "rms_ab_pymeshlab": r_ab["RMS"] / diag, "rms_ba_pymeshlab": r_ba["RMS"] / diag,
            "n_muestras_pymeshlab_ab": int(r_ab["n_samples"]), "n_muestras_pymeshlab_ba": int(r_ba["n_samples"]),
        })
    df = pd.DataFrame(filas)
    df["dif_rel_e95_pct"] = 100 * (df["e95_propio"] - df["e95_pymeshlab"]) / df["e95_pymeshlab"]
    df["dif_rel_chamfer_pct"] = 100 * (df["chamfer_propio"] - df["chamfer_pymeshlab"]) / df["chamfer_pymeshlab"]
    df["dif_rel_max_pct"] = 100 * (df["max_propio"] - df["hausdorff_pymeshlab"]) / df["hausdorff_pymeshlab"]
    df.to_csv(MET / "fase0_reproducibilidad.csv", index=False)
    resumen = {k: {"media": float(df[k].mean()), "max_abs": float(df[k].abs().max())}
               for k in ("dif_rel_e95_pct", "dif_rel_chamfer_pct", "dif_rel_max_pct")}
    resumen["pearson_e95"] = float(np.corrcoef(df["e95_propio"], df["e95_pymeshlab"])[0, 1])
    resumen["n_pares"] = len(df)
    _guardar_json("fase0_reproducibilidad_resumen.json", resumen)

    fig, ax = plt.subplots(figsize=(4.5, 4.5))
    ax.scatter(df["e95_pymeshlab"], df["e95_propio"], s=22)
    lim = [0, 1.05 * df[["e95_propio", "e95_pymeshlab"]].max().max()]
    ax.plot(lim, lim, "k:", lw=1)
    ax.set(xlabel="p95 de pymeshlab (máx. de ambas direcciones) / diagonal", ylabel="E95 propio",
           title="Reproducibilidad entre implementaciones")
    fig.tight_layout()
    fig.savefig(FIG / "fase0_reproducibilidad.png", dpi=150)
    print(df[["par", "e95_propio", "e95_pymeshlab", "dif_rel_e95_pct", "dif_rel_max_pct"]].to_string(index=False))
    print(json.dumps(resumen, indent=2))


# ------------------------------------------------------------------ humo de remesh_sizing
def paso_humo():
    c = CFG["humo_remesh"]
    N = CFG["calibracion"]["n_muestras"]
    dir_out = RAIZ / "derivados" / "fase0" / "humo_remesh"
    filas = []
    for n, (V, F) in _mallas().items():
        diag = M.diagonal_caja(V)
        z = (V[:, 2] - V[:, 2].min()) / np.ptp(V[:, 2])
        campos = {"uniforme": np.full(len(V), c["h_uniforme"] * diag),
                  "gradiente": (c["h_gradiente"][0] + (c["h_gradiente"][1] - c["h_gradiente"][0]) * z) * diag}
        for campo, h in campos.items():
            V2, F2, info = remallar(V, F, h, c["n_iter"], dir_salida=dir_out, nombre=f"{n}_{campo}")
            e = np.unique(np.sort(np.vstack([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]), axis=1), axis=0)
            L = np.linalg.norm(V2[e[:, 0]] - V2[e[:, 1]], axis=1) / diag
            zm = (0.5 * (V2[e[:, 0], 2] + V2[e[:, 1], 2]) - V[:, 2].min()) / np.ptp(V[:, 2])
            filas.append({"malla": n, "campo": campo, "caras": len(F2), "segundos": info["segundos"],
                          "arista_mediana": np.median(L), "arista_mediana_z_bajo": np.median(L[zm < 0.2]),
                          "arista_mediana_z_alto": np.median(L[zm > 0.8]),
                          "e95": M.e95(V, F, V2, F2, diag, N, 0),
                          **M.validez_topologica(V2, F2), **M.forma_caras(V2, F2)})
    df = pd.DataFrame(filas)
    df.to_csv(MET / "fase0_humo_remesh.csv", index=False)
    print(df[["malla", "campo", "caras", "arista_mediana", "arista_mediana_z_bajo", "arista_mediana_z_alto",
              "e95", "valida", "segundos"]].to_string(index=False))


PASOS = {"mallas": paso_mallas, "calibracion": paso_calibracion, "repetibilidad": paso_repetibilidad,
         "reproducibilidad": paso_reproducibilidad, "humo": paso_humo}

if __name__ == "__main__":
    MET.mkdir(exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    cual = sys.argv[1] if len(sys.argv) > 1 else "todo"
    tiempos = {}
    for nombre, fn in PASOS.items():
        if cual in ("todo", nombre):
            print(f"\n===== {nombre} (carga del sistema: {os.getloadavg()[0]:.2f})")
            t0 = time.perf_counter()
            fn()
            tiempos[nombre] = time.perf_counter() - t0
            print(f"[{nombre}] {tiempos[nombre]:.1f} s")
    if cual == "todo":
        _guardar_json("fase0_tiempos.json", {"segundos_por_paso": tiempos, "carga_1min_final": os.getloadavg()[0]})
