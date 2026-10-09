"""Imágenes de comparación para el reporte: pieza sin retopología, remallador base y remallador con mapa GNN.

Piezas de VAL (test_proxy no se toca), elegidas al azar con semilla; presupuesto 5,000 quads.
Escribe resultados/imagenes/ (paneles individuales y figuras compuestas) y metricas/comparacion_reporte.csv.
"""
import json
import subprocess
from concurrent.futures import ProcessPoolExecutor

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from piloto import mapas as Mp
from piloto import poligonal as P
from piloto import verificacion as Vf
from piloto.evaluacion import evaluar
from piloto.io_mallas import RAIZ, cargar_malla, cargar_yaml, entorno
from piloto.prediccion import predecir_densidad

B, N, SEMILLA, LADO, LIM = 5000, 6, 7, 1800, 1.5
CFG, MC, UM = cargar_yaml("config/fase2.yaml"), cargar_yaml("config/metricas.yaml"), cargar_yaml("config/fase2_verificador.yaml")
OUT = RAIZ / "resultados/imagenes"
TMP = RAIZ / "ejecuciones/comparacion_reporte"


def gnn(pid):
    g = np.load(RAIZ / f"derivados/grafos/{pid}.npz")
    Vg, Fg, a = g["V"], g["F"].astype(np.int64), g["areas"]
    rho, ver = Vf.con_respaldo(predecir_densidad(Vg, Fg, a, B), g["curv"], a, Vf.aristas_unicas(Fg), UM)
    Vd, Fd = cargar_malla(RAIZ / f"derivados/densas/{pid}.ply")
    r = evaluar(Vg, Fg, a, rho, B, Vd, Fd, CFG["tamano"], MC)
    X, caras = r.pop("_X", None), r.pop("_caras", None)
    if X is not None:
        P.guardar_obj_poligonal(RAIZ / f"salidas/comparacion_val/GNN/{B}/{pid}.obj", X, caras)
    rgb = (plt.get_cmap("coolwarm")(np.clip((np.log(rho * a.sum()) + LIM) / (2 * LIM), 0, 1))[:, :3] * 255).astype(np.uint8)
    TMP.mkdir(parents=True, exist_ok=True)
    with open(TMP / f"{pid}_mapa.ply", "w") as f:
        f.write(f"ply\nformat ascii 1.0\nelement vertex {len(Vg)}\nproperty float x\nproperty float y\nproperty float z\n"
                f"property uchar red\nproperty uchar green\nproperty uchar blue\nelement face {len(Fg)}\n"
                "property list uchar int vertex_indices\nend_header\n")
        np.savetxt(f, np.hstack([Vg, rgb]), fmt="%.6f %.6f %.6f %d %d %d")
        np.savetxt(f, np.hstack([np.full((len(Fg), 1), 3), Fg]), fmt="%d")
    return {"id": pid, "mapa": "GNN", "presupuesto": B, "respaldo": ver["respaldo"], "tri_densa": len(Fd), **r}


if __name__ == "__main__":
    cal = pd.read_csv(RAIZ / "metricas/fase2_calibracion_val.csv")
    uni = cal[(cal["mapa"] == "UNI") & (cal["presupuesto"] == B) & cal["fallo"].isna()].set_index("id")
    ids = pd.Series(sorted(uni.index)).sample(N, random_state=SEMILLA).tolist()
    csv = RAIZ / "metricas/comparacion_reporte.csv"
    if csv.exists() and set(pd.read_csv(csv)["id"]) == set(ids):      # el remallado con GNN ya está hecho
        res = pd.read_csv(csv)
    else:
        with ProcessPoolExecutor(6) as ex:
            res = pd.DataFrame(list(ex.map(gnn, ids)))
        res.to_csv(csv, index=False)
    res = res.set_index("id")
    OUT.mkdir(parents=True, exist_ok=True)
    lista = []
    for pid in ids:
        lista += [{"entrada": str(RAIZ / f"derivados/densas/{pid}.ply"), "salida": str(OUT / f"{pid}_1_sin_retopologia.png"), "modo": "alambre", "lado": LADO, "grosor": 0.00045},
                  {"entrada": str(RAIZ / f"salidas/fase2_val/UNI/{B}/{pid}.obj"), "salida": str(OUT / f"{pid}_2_remallador_base.png"), "modo": "alambre", "lado": LADO, "grosor": 0.0016},
                  {"entrada": str(TMP / f"{pid}_mapa.ply"), "salida": str(OUT / f"{pid}_3_mapa_gnn.png"), "modo": "color", "lado": LADO}]
        if (RAIZ / f"salidas/comparacion_val/GNN/{B}/{pid}.obj").exists():
            lista.append({"entrada": str(RAIZ / f"salidas/comparacion_val/GNN/{B}/{pid}.obj"), "salida": str(OUT / f"{pid}_4_remallador_gnn.png"), "modo": "alambre", "lado": LADO, "grosor": 0.0016})
    (TMP / "lista.json").write_text(json.dumps(lista))
    p = subprocess.run([entorno()["blender"], "-b", "--factory-startup", "--python", str(RAIZ / "src/blender/render_mapa.py"), "--",
                        str(TMP / "lista.json")], capture_output=True, text=True)
    (TMP / "blender.log").write_text(p.stdout + p.stderr)

    WIRE = [("1_sin_retopologia", "Sin retopología (malla densa)"), ("2_remallador_base", "Remallador base (QuadriFlow, densidad uniforme)"),
            ("4_remallador_gnn", "Remallador + mapa de densidad de la GNN")]
    MAPA = ("3_mapa_gnn", "Mapa de densidad de la GNN (azul = menos denso, rojo = más)")

    def pie(pid, c):
        if c == "1_sin_retopologia":
            return f"{int(res.loc[pid, 'tri_densa']):,} triángulos"
        if c == "3_mapa_gnn":
            return "respaldo CURV" if res.loc[pid, "respaldo"] else ""
        r = uni.loc[pid] if c == "2_remallador_base" else res.loc[pid]
        return f"{int(r['caras']):,} quads · E95 {r['e95']:.4f}"

    def figura(sub, cols, ruta, lado_pulg=6.0, dpi=300):
        """Figura de alta resolución: cada panel mide lado_pulg × dpi píxeles (1,800 px por panel)."""
        fig, ax = plt.subplots(len(sub), len(cols), figsize=(lado_pulg * len(cols), (lado_pulg + 0.45) * len(sub)), squeeze=False)
        for i, pid in enumerate(sub):
            for j, (c, t) in enumerate(cols):
                f = OUT / f"{pid}_{c}.png"
                if f.exists():
                    ax[i, j].imshow(plt.imread(f), interpolation="none")
                ax[i, j].set_xticks([]); ax[i, j].set_yticks([])
                for sp in ax[i, j].spines.values():
                    sp.set_visible(False)
                if i == 0:
                    ax[i, j].set_title(t, fontsize=15, pad=10)
                ax[i, j].set_xlabel(pie(pid, c), fontsize=13, labelpad=6)
        fig.subplots_adjust(left=0.005, right=0.995, top=1 - 0.5 / ((lado_pulg + 0.45) * len(sub)), bottom=0.35 / ((lado_pulg + 0.45) * len(sub)),
                            wspace=0.02, hspace=0.09)
        fig.savefig(ruta, dpi=dpi)
        plt.close(fig)

    for k, pid in enumerate(ids, 1):                       # una figura por pieza: 3 mallas de alambre a 1,800 px
        figura([pid], WIRE, OUT / f"comparacion_pieza_{k}.png")
        figura([pid], WIRE[:2] + [MAPA] + WIRE[2:], OUT / f"comparacion_pieza_{k}_con_mapa.png")
    figura(ids, WIRE, OUT / "comparacion_todas.png", lado_pulg=5.0, dpi=240)    # 1,200 px por panel
    for viejo in ("comparacion_1.png", "comparacion_2.png", "comparacion_3.png"):
        (OUT / viejo).unlink(missing_ok=True)
    pd.set_option("display.width", 200)
    print(res.reset_index()[["id", "caras", "e95", "valida", "respaldo", "error_presupuesto", "vertices_regulares"]].to_string(index=False))
    print(uni.loc[ids, ["caras", "e95", "valida"]].to_string())
