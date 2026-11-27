"""Fase 2 (val, repetición v2): render de una pieza representativa del cociente E95 ORÁCULO/CURV a 10,000 caras.

Candidatas: piezas de val con las 3 semillas válidas y no anómalas (E95 <= 3 × la mínima de su condición) en los 3 mapas.
Se elige la pieza y la semilla que minimizan |log(cociente de la semilla / objetivo)| + |log(cociente medio / objetivo)|,
con objetivo = mediana por grupo del análisis principal de metricas/fase2_val_v2_contrastes.csv.
Las tres mallas son de la misma semilla; misma cámara e iluminación (src/blender/render_tripanel.py).

Escribe analisis/figuras/fase2_mediana_oraculo_curv_10k_v2.png y los paneles en ejecuciones/fase2_render_mediana_v2/.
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
OUT = RAIZ / "ejecuciones/fase2_render_mediana_v2"
OUT.mkdir(parents=True, exist_ok=True)
MAPAS = [("UNI", "UNI (uniforme)"), ("CURV", "CURV (curvatura)"), ("ORACULO", "ORÁCULO (artista)")]

con = pd.read_csv(RAIZ / "metricas/fase2_val_v2_contrastes.csv")
objetivo = con[con["analisis"].str.startswith("principal") & (con["presupuesto"] == B) & (con["contraste"] == "ORACULO/CURV")]["mediana_cociente_grupo"].item()
cal = pd.read_csv(RAIZ / "metricas/fase2_calibracion_val_v2.csv")
d = cal[(cal["presupuesto"] == B) & cal["fallo"].isna() & cal["valida"].astype("boolean").fillna(False).astype(bool)].copy()
d["L"] = np.log(d["e95"])
d = d[np.exp(d["L"] - d.groupby(["id", "mapa"])["L"].transform("min")) <= 3.0]  # sin corridas anómalas
d = d[d.groupby("id")["L"].transform("size") == 9]  # las 3 semillas de los 3 mapas
media = d.groupby(["id", "mapa"])["L"].mean().unstack()
r_media = media["ORACULO"] - media["CURV"]
x = d.pivot(index=["id", "semilla"], columns="mapa", values="L")
r_sem = x["ORACULO"] - x["CURV"]
lo = np.log(objetivo)
puntaje = (r_sem - lo).abs() + (r_media - lo).abs().reindex(r_sem.index.get_level_values("id")).to_numpy()
pid, SEM = puntaje.idxmin()
r = np.exp(r_sem.xs(SEM, level="semilla"))
print(f"objetivo {objetivo:.4f}; pieza {pid}; semilla {SEM}; cociente de la semilla {r[pid]:.4f}; cociente medio de 3 semillas {np.exp(r_media[pid]):.4f}; candidatas {len(media)}")
d = d[d["semilla"] == SEM]

trabajo = {"lado": LADO, "grosor": GROSOR,
           "mallas": [{"entrada": str(RAIZ / f"salidas/fase2_val_v2/{m}/{B}/s{SEM}/{pid}.obj"), "salida": str(OUT / f"{pid}_{m}.png")} for m, _ in MAPAS]}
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
fig.suptitle(f"Pieza de val {pid} · presupuesto {B:,} · semilla {SEM} · E95 ORÁCULO/CURV = {r[pid]:.2f} (media de 3 semillas {np.exp(r_media[pid]):.2f}; mediana por grupo {objetivo:.2f}) · E95 en unidades de la diagonal",
             fontsize=12, y=0.995)
fig.subplots_adjust(left=0.005, right=0.995, top=1 - 0.62 / (lado_pulg + 0.75), bottom=0.3 / (lado_pulg + 0.75), wspace=0.01)
ruta = RAIZ / "analisis/figuras/fase2_mediana_oraculo_curv_10k_v2.png"
fig.savefig(ruta, dpi=DPI)
print("ok", ruta, {m: float(filas.loc[m, "e95"]) for m, _ in MAPAS})
