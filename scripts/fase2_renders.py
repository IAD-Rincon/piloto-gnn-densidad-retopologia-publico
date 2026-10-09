"""Fase 2: renders de 5 piezas de val con los mapas UNI, CURV y ORÁCULO y la malla de quads resultante (5,000 caras).

Color: log de la densidad relativa a la uniforme, misma escala en todos los paneles (azul = menos densa, rojo = más).
"""
import json
import subprocess

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from piloto import mapas as Mp
from piloto.io_mallas import RAIZ, entorno

LIM, B, N = 1.5, 5000, 5
OUT = RAIZ / "ejecuciones/fase2_renders"
OUT.mkdir(parents=True, exist_ok=True)


def ply_color(ruta, V, F, valores):
    rgb = (plt.get_cmap("coolwarm")(np.clip((valores + LIM) / (2 * LIM), 0, 1))[:, :3] * 255).astype(np.uint8)
    with open(ruta, "w") as f:
        f.write(f"ply\nformat ascii 1.0\nelement vertex {len(V)}\nproperty float x\nproperty float y\nproperty float z\n"
                f"property uchar red\nproperty uchar green\nproperty uchar blue\nelement face {len(F)}\n"
                "property list uchar int vertex_indices\nend_header\n")
        np.savetxt(f, np.hstack([V, rgb]), fmt="%.6f %.6f %.6f %d %d %d")
        np.savetxt(f, np.hstack([np.full((len(F), 1), 3), F]), fmt="%d")


cal = pd.read_csv(RAIZ / "metricas/fase2_calibracion_val.csv")
completas = cal[(cal["presupuesto"] == B) & cal["fallo"].isna()].groupby("id").size()
ids = pd.Series(sorted(completas[completas == 3].index)).sample(N, random_state=3).tolist()
lista = []
for pid in ids:
    g = np.load(RAIZ / f"derivados/grafos/{pid}.npz")
    V, F, a = g["V"], g["F"], g["areas"]
    for mapa, rho in (("UNI", Mp.mapa_uni(a)), ("CURV", g["curv"]), ("ORACULO", g["oraculo"])):
        ply_color(OUT / f"{pid}_{mapa}.ply", V, F, np.log(rho * a.sum()))
        lista.append({"entrada": str(OUT / f"{pid}_{mapa}.ply"), "salida": str(OUT / f"{pid}_{mapa}_mapa.png"), "modo": "color"})
        lista.append({"entrada": str(RAIZ / f"salidas/fase2_val/{mapa}/{B}/{pid}.obj"),
                      "salida": str(OUT / f"{pid}_{mapa}_quads.png"), "modo": "alambre"})
    lista.append({"entrada": str(RAIZ / f"referencias/man_proxy/{pid}.obj"), "salida": str(OUT / f"{pid}_artista.png"), "modo": "alambre"})
(OUT / "lista.json").write_text(json.dumps(lista))
p = subprocess.run([entorno()["blender"], "-b", "--factory-startup", "--python", str(RAIZ / "src/blender/render_mapa.py"), "--",
                    str(OUT / "lista.json")], capture_output=True, text=True)
(OUT / "blender.log").write_text(p.stdout + p.stderr)

cols = ["artista", "UNI_mapa", "CURV_mapa", "ORACULO_mapa", "UNI_quads", "CURV_quads", "ORACULO_quads"]
tit = ["malla del artista", "mapa UNI", "mapa CURV", "mapa ORÁCULO", "quads con UNI", "quads con CURV", "quads con ORÁCULO"]
fig, ax = plt.subplots(N, len(cols), figsize=(2.6 * len(cols), 2.7 * N))
for i, pid in enumerate(ids):
    for j, c in enumerate(cols):
        ax[i, j].imshow(plt.imread(OUT / f"{pid}_{c}.png"))
        ax[i, j].axis("off")
        if i == 0:
            ax[i, j].set_title(tit[j], fontsize=10)
        if j >= 4:
            r = cal[(cal["id"] == pid) & (cal["mapa"] == c.split("_")[0]) & (cal["presupuesto"] == B)].iloc[0]
            ax[i, j].text(0.5, -0.02, f"{int(r.caras)} caras · E95 {r.e95:.4f}", transform=ax[i, j].transAxes, ha="center", va="top", fontsize=8)
    ax[i, 0].text(0.0, 1.0, pid[:30], transform=ax[i, 0].transAxes, fontsize=7, va="bottom")
fig.suptitle(f"Fase 2 · 5 piezas de val · color = log de la densidad relativa a la uniforme (−{LIM} azul … +{LIM} rojo) · presupuesto {B}", fontsize=11)
fig.tight_layout()
fig.savefig(RAIZ / "analisis/figuras/fase2_mapas_y_quads.png", dpi=110)
pd.DataFrame({"id": ids}).to_csv(RAIZ / "metricas/fase2_renders_ids.csv", index=False)
print("ok", ids)
