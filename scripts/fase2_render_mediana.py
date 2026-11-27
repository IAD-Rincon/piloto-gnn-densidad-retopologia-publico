"""Fase 2 (val): render de la pieza cuyo cociente E95 ORÁCULO/CURV a 10,000 caras está más cerca de la mediana por grupo.

Elige, entre las piezas de val con las tres mallas (UNI, CURV, ORÁCULO) válidas a 10,000 caras, la de cociente más
cercano a la mediana por grupo de metricas/fase2_val_contrastes_e95_holm.csv. Renderiza sus tres mallas con la misma
cámara e iluminación (src/blender/render_tripanel.py, alambre sobre sólido) y arma un PNG de tres paneles a 300 ppp.

Escribe analisis/figuras/fase2_mediana_oraculo_curv_10k.png y los paneles en ejecuciones/fase2_render_mediana/.
"""
import json
import subprocess

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from piloto.io_mallas import RAIZ, entorno

B, LADO, DPI, GROSOR = 10000, 1800, 300, 0.0011
OUT = RAIZ / "ejecuciones/fase2_render_mediana"
OUT.mkdir(parents=True, exist_ok=True)
MAPAS = [("UNI", "UNI (uniforme)"), ("CURV", "CURV (curvatura)"), ("ORACULO", "ORÁCULO (artista)")]

holm = pd.read_csv(RAIZ / "metricas/fase2_val_contrastes_e95_holm.csv")
objetivo = holm.query("conjunto == 'todas' and presupuesto == @B and contraste == 'ORACULO/CURV'")["mediana_cociente_grupo"].item()
cal = pd.read_csv(RAIZ / "metricas/fase2_calibracion_val.csv")
d = cal[(cal["presupuesto"] == B) & cal["fallo"].isna()]
e95 = d.pivot(index="id", columns="mapa", values="e95")
validas = d.pivot(index="id", columns="mapa", values="valida").astype(bool).all(axis=1)
r = (e95["ORACULO"] / e95["CURV"])[validas.reindex(e95.index, fill_value=False)]
pid = (r - objetivo).abs().idxmin()
print(f"objetivo {objetivo:.4f}; pieza {pid}; cociente {r[pid]:.4f}")

trabajo = {"lado": LADO, "grosor": GROSOR,
           "mallas": [{"entrada": str(RAIZ / f"salidas/fase2_val/{m}/{B}/{pid}.obj"), "salida": str(OUT / f"{pid}_{m}.png")} for m, _ in MAPAS]}
(OUT / "trabajo.json").write_text(json.dumps(trabajo, indent=1))
p = subprocess.run([entorno()["blender"], "-b", "--factory-startup", "--python", str(RAIZ / "src/blender/render_tripanel.py"), "--",
                    str(OUT / "trabajo.json")], capture_output=True, text=True)
(OUT / "blender.log").write_text(p.stdout + p.stderr)
p.check_returncode()

filas = d[d["id"] == pid].set_index("mapa")
lado_pulg = LADO / DPI
fig, ax = plt.subplots(1, 3, figsize=(3 * lado_pulg, lado_pulg + 0.75))
for a, (m, nombre) in zip(ax, MAPAS):
    a.imshow(plt.imread(OUT / f"{pid}_{m}.png"))
    a.axis("off")
    f = filas.loc[m]
    a.set_title(nombre, fontsize=15, pad=6)
    a.text(0.5, -0.01, f"E95 = {f.e95:.6f}  ·  {int(f.caras):,} caras", transform=a.transAxes, ha="center", va="top", fontsize=13)
fig.suptitle(f"Pieza de val {pid} · presupuesto {B:,} · E95 ORÁCULO/CURV = {r[pid]:.2f} (mediana por grupo {objetivo:.2f}) · E95 en unidades de la diagonal",
             fontsize=12, y=0.995)
fig.subplots_adjust(left=0.005, right=0.995, top=1 - 0.62 / (lado_pulg + 0.75), bottom=0.3 / (lado_pulg + 0.75), wspace=0.01)
ruta = RAIZ / "analisis/figuras/fase2_mediana_oraculo_curv_10k.png"
fig.savefig(ruta, dpi=DPI)
print("ok", ruta, {m: float(filas.loc[m, "e95"]) for m, _ in MAPAS})
