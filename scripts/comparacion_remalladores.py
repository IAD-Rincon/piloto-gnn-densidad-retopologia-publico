"""Imágenes para el reporte: los remalladores probados en el piloto, sobre las mismas 6 piezas de val.

Columnas: malla densa · triángulos (remesh_sizing, CGAL) · quads Gmsh (descartado) · QuadriFlow base · QuadriFlow + GNN.
Todos con tamaño uniforme salvo la última columna. Triángulos: 10,000 (mismo número de vértices que 5,000 quads).
Escribe resultados/imagenes/remalladores_*.png y metricas/comparacion_remalladores.csv.
"""
import json
import subprocess
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from piloto import metricas as M
from piloto import poligonal as P
from piloto.io_mallas import RAIZ, cargar_malla, cargar_yaml, entorno, guardar_obj

B, TRI, LADO, LIMITE_GMSH = 5000, 10000, 1800, 240
MC = cargar_yaml("config/metricas.yaml")
OUT, TMP, SAL = RAIZ / "resultados/imagenes", RAIZ / "ejecuciones/comparacion_reporte", RAIZ / "salidas/comparacion_val"


def triangulos(pid):
    """remesh_sizing con h uniforme, ajustado hasta ±5 % de TRI triángulos."""
    from piloto.remallado import remallar

    g = np.load(RAIZ / f"derivados/grafos/{pid}.npz")
    Vg, Fg = g["V"], g["F"].astype(np.int64)
    h = np.sqrt(4 * g["areas"].sum() / (np.sqrt(3) * TRI))
    for it in range(1, 9):
        V2, F2, info = remallar(Vg, Fg, np.full(len(Vg), h), 5)
        if abs(len(F2) - TRI) / TRI <= 0.05:
            break
        h *= np.sqrt(len(F2) / TRI)
    guardar_obj(SAL / f"TRI/{pid}.obj", V2, F2)
    Vd, Fd = cargar_malla(RAIZ / f"derivados/densas/{pid}.ply")
    val = M.validez_topologica(V2, F2, autointersecciones=False)
    return {"id": pid, "remallador": "triangulos_cgal", "caras": len(F2), "prop_quads": 0.0, "iteraciones": it,
            "e95": M.e95(Vd, Fd, V2, F2, 1.0, MC["n_muestras_e95"], MC["semilla_medicion"]),
            "valida": bool(val["valida"]), "segundos": info["segundos"]}


def gmsh_uno(pid):
    """Se ejecuta en un proceso aparte (python este_script.py --gmsh <id>) porque Gmsh puede quedarse colgado."""
    from piloto.remallado_quads import remallar_quads_gmsh

    g = np.load(RAIZ / f"derivados/grafos/{pid}.npz")
    Vg, Fg = g["V"], g["F"].astype(np.int64)
    X, Q, T = remallar_quads_gmsh(Vg, Fg, np.full(len(Vg), np.sqrt(g["areas"].sum() / B)))
    caras = [q for q in Q] + [t for t in T]
    P.guardar_obj_poligonal(SAL / f"GMSH/{pid}.obj", X, caras)
    Ft = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]], T])
    Vd, Fd = cargar_malla(RAIZ / f"derivados/densas/{pid}.ply")
    val = M.validez_topologica(X, Ft, autointersecciones=False)
    print("RES " + json.dumps({"caras": len(caras), "prop_quads": len(Q) / len(caras),
                               "e95": M.e95(Vd, Fd, X, Ft, 1.0, MC["n_muestras_e95"], MC["semilla_medicion"]),
                               "valida": bool(val["valida"])}), flush=True)


def gmsh(pid):
    fila = {"id": pid, "remallador": "quads_gmsh"}
    try:
        p = subprocess.run([sys.executable, __file__, "--gmsh", pid], capture_output=True, text=True, timeout=LIMITE_GMSH)
        res = [l for l in p.stdout.splitlines() if l.startswith("RES ")]
        if res:
            fila.update(json.loads(res[-1][4:]))
        else:
            err = [l for l in p.stderr.splitlines() if l.startswith("Exception:")]
            fila["fallo"] = err[-1][11:] if err else f"código {p.returncode}"
    except subprocess.TimeoutExpired:
        fila["fallo"] = f"sin respuesta en {LIMITE_GMSH} s"
    return fila


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--gmsh":
        gmsh_uno(sys.argv[2])
        sys.exit(0)
    gn = pd.read_csv(RAIZ / "metricas/comparacion_reporte.csv")
    ids = gn["id"].tolist()
    cal = pd.read_csv(RAIZ / "metricas/fase2_calibracion_val.csv")
    uni = cal[(cal["mapa"] == "UNI") & (cal["presupuesto"] == B)].set_index("id")
    filas = [triangulos(i) for i in ids] + [gmsh(i) for i in ids]
    filas += [{"id": i, "remallador": "quadriflow_base", "caras": int(uni.loc[i, "caras"]), "prop_quads": uni.loc[i, "prop_quads"],
               "e95": uni.loc[i, "e95"], "valida": bool(uni.loc[i, "valida"])} for i in ids]
    filas += [{"id": r.id, "remallador": "quadriflow_gnn", "caras": int(r.caras), "prop_quads": r.prop_quads, "e95": r.e95,
               "valida": bool(r.valida)} for r in gn.itertuples()]
    df = pd.DataFrame(filas)
    if "fallo" not in df:
        df["fallo"] = np.nan
    df.to_csv(RAIZ / "metricas/comparacion_remalladores.csv", index=False)

    lista = []
    for pid in ids:
        lista.append({"entrada": str(SAL / f"TRI/{pid}.obj"), "salida": str(OUT / f"{pid}_5_triangulos_cgal.png"), "modo": "alambre", "lado": LADO, "grosor": 0.0013})
        if (SAL / f"GMSH/{pid}.obj").exists() and df[(df.id == pid) & (df.remallador == "quads_gmsh")]["fallo"].isna().all():
            lista.append({"entrada": str(SAL / f"GMSH/{pid}.obj"), "salida": str(OUT / f"{pid}_6_quads_gmsh.png"), "modo": "alambre", "lado": LADO, "grosor": 0.0016})
    (TMP / "lista_remalladores.json").write_text(json.dumps(lista))
    p = subprocess.run([entorno()["blender"], "-b", "--factory-startup", "--python", str(RAIZ / "src/blender/render_mapa.py"), "--",
                        str(TMP / "lista_remalladores.json")], capture_output=True, text=True)
    (TMP / "blender_remalladores.log").write_text(p.stdout + p.stderr)

    cols = [("1_sin_retopologia", None, "Sin retopología\n(malla densa)"),
            ("5_triangulos_cgal", "triangulos_cgal", "Remallador de triángulos\n(CGAL, primer diseño)"),
            ("6_quads_gmsh", "quads_gmsh", "Quads con Gmsh\n(descartado)"),
            ("2_remallador_base", "quadriflow_base", "QuadriFlow base\n(densidad uniforme)"),
            ("4_remallador_gnn", "quadriflow_gnn", "QuadriFlow + mapa\nde la GNN")]

    def figura(sub, ruta, lado=6.0, dpi=300):
        alto = lado + 0.5
        fig, ax = plt.subplots(len(sub), len(cols), figsize=(lado * len(cols), alto * len(sub)), squeeze=False)
        for i, pid in enumerate(sub):
            for j, (c, rem, t) in enumerate(cols):
                a = ax[i, j]
                a.set_xticks([]); a.set_yticks([])
                for sp in a.spines.values():
                    sp.set_visible(False)
                if i == 0:
                    a.set_title(t, fontsize=15, pad=10)
                r = df[(df.id == pid) & (df.remallador == rem)].iloc[0] if rem else None
                f = OUT / f"{pid}_{c}.png"
                if r is not None and isinstance(r["fallo"], str):
                    a.set_facecolor("#c4c4c4")
                    a.text(0.5, 0.5, "El remallador falló:\n" + r["fallo"][:60].replace(" for ", "\nfor "), ha="center", va="center",
                           fontsize=13, transform=a.transAxes, wrap=True)
                    a.set_xlabel("sin malla", fontsize=13, labelpad=6)
                    continue
                if f.exists():
                    a.imshow(plt.imread(f), interpolation="none")
                if r is None:
                    a.set_xlabel(f"{int(gn.set_index('id').loc[pid, 'tri_densa']):,} triángulos", fontsize=13, labelpad=6)
                else:
                    tipo = "triángulos" if r["prop_quads"] == 0 else ("quads" if r["prop_quads"] == 1 else f"caras ({100 * r['prop_quads']:.1f} % quads)")
                    extra = "" if r["valida"] else " · no válida"
                    a.set_xlabel(f"{int(r['caras']):,} {tipo} · E95 {r['e95']:.4f}{extra}", fontsize=13, labelpad=6)
        fig.subplots_adjust(left=0.004, right=0.996, top=1 - 0.75 / (alto * len(sub)), bottom=0.4 / (alto * len(sub)), wspace=0.02, hspace=0.1)
        fig.savefig(ruta, dpi=dpi)
        plt.close(fig)

    for k, pid in enumerate(ids, 1):
        figura([pid], OUT / f"remalladores_pieza_{k}.png")
    figura(ids, OUT / "remalladores_todas.png", lado=4.0, dpi=300)
    pd.set_option("display.width", 220)
    print(df.to_string(index=False))
