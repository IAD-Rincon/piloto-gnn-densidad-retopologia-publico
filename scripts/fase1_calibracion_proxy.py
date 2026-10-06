"""C3 / E-005: calibración del proxy de quads (P sintéticas vs N1 escaneos vs N2 remallado isotrópico).

Escribe metricas/fase1_calibracion_proxy.csv, metricas/fase1_calibracion_proxy_resumen.json y figuras.
"""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from piloto import componentes as C
from piloto import estadistica as E
from piloto import metricas as M
from piloto.datos import descargar_glbs
from piloto.io_mallas import RAIZ, cargar_yaml, guardar_ply, rel, sha256
from piloto.proxy_quads import medir_proxy
from piloto.remallado import remallar

CFG = cargar_yaml("config/fase1_proxy.yaml")
CP = cargar_yaml("config/fase1.yaml")["componente_principal"]
N = cargar_yaml("config/metricas.yaml")["n_muestras_e95"]
DIR = RAIZ / "derivados/fase1/proxy"
MET, FIG = RAIZ / "metricas", RAIZ / "analisis/figuras"


def principal_desde_glb(ruta_glb, ruta_ply):
    """Mismo camino que el filtro real: fusión → limpieza → componente principal → reparación."""
    V, F = C.cargar_glb_fusionado(ruta_glb)
    F, _ = C.limpiar_caras(V, F)
    Vp, Fp, cp = C.componente_principal(V, F)
    Vr, Fr, rep = C.reparar_manifold(Vp, Fp, CP["tol_e95_reparacion"], N)
    guardar_ply(ruta_ply, Vr, Fr)
    return Vr, Fr, {"area_rel_principal": cp["area_rel_principal"], "tri": len(Fr), "manifold": rep["manifold"],
                    "reparacion_aceptada": rep["aceptada"]}


def remallar_a_n_caras(V, F, objetivo):
    """Remallado isotrópico uniforme hasta ±tolerancia del número de triángulos objetivo."""
    g = CFG["grupo_N2"]
    h = np.sqrt(4 * M.areas_caras(V, F).sum() / (np.sqrt(3) * objetivo))
    for it in range(1, g["max_iter_biseccion"] + 1):
        V2, F2, _ = remallar(V, F, np.full(len(V), h), g["n_iter_remallado"])
        err = (len(F2) - objetivo) / objetivo
        if abs(err) <= g["tolerancia_caras"]:
            break
        h *= np.sqrt(len(F2) / objetivo)
    return V2, F2, {"h": float(h), "iteraciones": it, "error_caras": float(err)}


def main():
    filas, mallas = [], {}
    # ---- P: sintéticas (P2), trianguladas por el exportador glTF
    manifiesto = json.loads((DIR / "P2/manifiesto.json").read_text())
    for mid, rec in manifiesto.items():
        Vp, Fp, info = principal_desde_glb(DIR / f"P2/{mid}.glb", DIR / f"P/{mid}.ply")
        mallas[f"P|{mid}"] = DIR / f"P/{mid}.ply"
        filas.append({"grupo": "P", "subgrupo": "P2_sintetica", "modelo": mid, "origen": rel(DIR / f"P2/{mid}.glb"),
                      "sha256_origen": sha256(DIR / f"P2/{mid}.glb"), "quads_originales": rec["quads"],
                      "caras_originales": rec["caras"], "receta": json.dumps({k: rec[k] for k in
                                                                              ("base", "extrusiones", "subdivision", "deformaciones")}), **info})
        # ---- N2: misma forma, remallado isotrópico uniforme
        V2, F2, rem = remallar_a_n_caras(Vp, Fp, len(Fp))
        guardar_ply(DIR / f"N2/{mid}.ply", V2, F2)
        mallas[f"N2|{mid}"] = DIR / f"N2/{mid}.ply"
        diag = M.diagonal_caja(Vp)
        filas.append({"grupo": "N2", "subgrupo": "N2_remallado_de_P", "modelo": mid, "origen": rel(DIR / f"P/{mid}.ply"),
                      "tri": len(F2), "manifold": C.medidas_topologicas(V2, F2)["manifold"],
                      "e95_vs_P": M.e95(Vp, Fp, V2, F2, diag, N, 0), **{f"remallado_{k}": v for k, v in rem.items()}})
    # ---- N1: escaneos (los del lote 1 + nuevos hasta n)
    g1 = CFG["grupo_N1"]
    lote = pd.read_csv(MET / "fase1_lote50.csv")
    del_lote = lote[lote["style"] == "scanned"]["uid"].tolist()
    cand = pd.read_csv(RAIZ / "grupos/candidatos_anotacion.csv.gz")
    cand = cand[(cand["style"] == "scanned") & ~cand["uid"].isin(lote["uid"])]
    nuevos = cand.sample(n=g1["n"] - len(del_lote), random_state=g1["semilla"])["uid"].tolist()
    rutas = descargar_glbs(del_lote + nuevos)
    for uid in del_lote + nuevos:
        fila = {"grupo": "N1", "subgrupo": "N1_lote1" if uid in del_lote else "N1_nuevo", "modelo": uid}
        if uid not in rutas:
            fila["error"] = "descarga fallida"
        else:
            try:
                _, _, info = principal_desde_glb(rutas[uid], DIR / f"N1/{uid}.ply")
                mallas[f"N1|{uid}"] = DIR / f"N1/{uid}.ply"
                fila.update({"origen": rel(rutas[uid]), "sha256_origen": sha256(rutas[uid]), **info})
            except Exception as e:
                fila["error"] = repr(e)[:300]
        filas.append(fila)

    px = medir_proxy(mallas, RAIZ / "ejecuciones/fase1_proxy/medicion", CFG["proxy"]["configs"])
    largo = []
    for f in filas:
        r = px.get(f"{f['grupo']}|{f['modelo']}", {})
        for cfg in CFG["proxy"]["configs"]:
            m = r.get(cfg, {})
            largo.append({**f, "config": cfg, "caras_tras_proxy": m.get("caras"), "quads_tras_proxy": m.get("quads"),
                          "proxy": m.get("proxy"), "error_proxy": m.get("error")})
    df = pd.DataFrame(largo)
    df.to_csv(MET / "fase1_calibracion_proxy.csv", index=False)
    analizar(df)


def analizar(df):
    a = CFG["analisis"]
    prim = CFG["proxy"]["configuracion_primaria"]
    ok = df[df["proxy"].notna()]
    res = {"criterio": a["criterio"], "configuracion_primaria": prim, "por_config": {},
           "n": ok[ok["config"] == prim].groupby("grupo")["modelo"].nunique().to_dict(),
           "excluidos": df[df["proxy"].isna() & (df["config"] == prim)].reindex(columns=["grupo", "modelo", "error", "error_proxy"])
           .to_dict(orient="records")}
    for cfg, g in ok.groupby("config"):
        P = g[g["grupo"] == "P"].set_index("modelo")["proxy"].to_dict()
        N1 = g[g["grupo"] == "N1"].set_index("modelo")["proxy"].to_dict()
        N2 = g[g["grupo"] == "N2"].set_index("modelo")["proxy"].to_dict()
        p, n1, n2 = list(P.values()), list(N1.values()), list(N2.values())
        y = E.umbral_youden(p, n1 + n2)
        pares = [(P[m], N2[m]) for m in P if m in N2]
        w = stats.wilcoxon([x for x, _ in pares], [z for _, z in pares])
        dif = np.array([x - z for x, z in pares])
        r = {"descriptivos": {k: {"n": len(v), "media": float(np.mean(v)), "s": float(np.std(v, ddof=1)),
                                  "min": float(np.min(v)), "q25": float(np.percentile(v, 25)),
                                  "mediana": float(np.median(v)), "q75": float(np.percentile(v, 75)),
                                  "max": float(np.max(v))} for k, v in (("P", p), ("N1", n1), ("N2", n2))},
             "auc_P_vs_N1": E.auc(p, n1), "auc_P_vs_N2": E.auc(p, n2), "auc_P_vs_N1uN2": E.auc(p, n1 + n2),
             "youden": y, "sens_espec_por_grupo_en_umbral": {"especificidad_N1": E.sens_espec(p, n1, y["umbral"])[1],
                                                             "especificidad_N2": E.sens_espec(p, n2, y["umbral"])[1]},
             "ic95_bootstrap": E.bootstrap_agrupado(P, N1, N2, y["umbral"], a["bootstrap_remuestreos"],
                                                    a["bootstrap_semilla"]),
             "wilcoxon_P_vs_N2": {"n_pares": len(pares), "estadistico": float(w.statistic), "p": float(w.pvalue),
                                  "dif_mediana": float(np.median(dif)), "dif_min": float(dif.min()),
                                  "dif_max": float(dif.max()), "pares_con_P_mayor": int((dif > 0).sum())}}
        r["cumple_criterio"] = bool(r["auc_P_vs_N1uN2"] >= a["criterio"]["auc_min"]
                                    and y["especificidad"] >= a["criterio"]["especificidad_min"])
        res["por_config"][cfg] = r
    (MET / "fase1_calibracion_proxy_resumen.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))

    cfgs = list(CFG["proxy"]["configs"])
    fig, ax = plt.subplots(1, len(cfgs), figsize=(4.2 * len(cfgs), 4.2), sharey=True)
    rng = np.random.default_rng(0)
    for k, cfg in enumerate(cfgs):
        g = ok[ok["config"] == cfg]
        datos = [g[g["grupo"] == x]["proxy"].to_numpy() for x in ("P", "N1", "N2")]
        ax[k].boxplot(datos, tick_labels=["P (quad\nsintéticas)", "N1\n(escaneos)", "N2 (P remallada\nisotrópica)"],
                      showfliers=False, widths=0.5)
        for i, v in enumerate(datos):
            ax[k].scatter(1 + i + rng.uniform(-0.12, 0.12, len(v)), v, s=14, alpha=0.7, zorder=3)
        ax[k].axhline(res["por_config"][cfg]["youden"]["umbral"], color="k", ls=":", lw=1)
        c = CFG["proxy"]["configs"][cfg]
        ax[k].set_title(f"{cfg} ({c['face_threshold_deg']:.0f}°/{c['shape_threshold_deg']:.0f}°)", fontsize=10)
        ax[k].tick_params(axis="x", labelsize=8)
    ax[0].set_ylabel("proxy de quads (fracción de caras quad)")
    fig.tight_layout()
    fig.savefig(FIG / "fase1_proxy_distribuciones.png", dpi=150)

    fig, ax = plt.subplots(1, len(cfgs), figsize=(4.2 * len(cfgs), 4.2))
    for k, cfg in enumerate(cfgs):
        g = ok[ok["config"] == cfg]
        p = g[g["grupo"] == "P"]["proxy"].to_numpy()
        for neg, et in ((["N1"], "P vs N1"), (["N2"], "P vs N2"), (["N1", "N2"], "P vs N1 ∪ N2")):
            n = g[g["grupo"].isin(neg)]["proxy"].to_numpy()
            us = np.r_[np.inf, np.sort(np.unique(np.r_[p, n]))[::-1], -np.inf]
            ax[k].plot([np.mean(n >= u) for u in us], [np.mean(p >= u) for u in us], label=f"{et} (AUC {E.auc(p, n):.3f})")
        ax[k].plot([0, 1], [0, 1], "k:", lw=0.8)
        ax[k].set(xlabel="1 − especificidad", ylabel="sensibilidad", title=cfg)
        ax[k].legend(fontsize=7, loc="lower right")
    fig.tight_layout()
    fig.savefig(FIG / "fase1_proxy_roc.png", dpi=150)
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "analizar":   # reanaliza el CSV ya medido, sin volver a medir
        analizar(pd.read_csv(MET / "fase1_calibracion_proxy.csv"))
    else:
        main()
