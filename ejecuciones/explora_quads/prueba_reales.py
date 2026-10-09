"""Exploración E-008: remallado en quads con Gmsh sobre piezas reales (una pieza por proceso)."""
import json, sys, time
import numpy as np
from piloto import metricas as M
from piloto.io_mallas import RAIZ, cargar_malla
from piloto.mallas_prueba import decimar_qem
from piloto.remallado_quads import remallar_quads_gmsh

pid, presupuesto, campo = sys.argv[1], int(sys.argv[2]), sys.argv[3]
V, F = cargar_malla(RAIZ / f"derivados/densas/{pid}.ply")
Vg, Fg = decimar_qem(V, F, 40000)                     # malla del grafo: ~20k vértices
area = M.areas_caras(Vg, Fg).sum()
h0 = np.sqrt(area / presupuesto)                      # quads: caras ≈ área / h²
if campo == "uniforme":
    h = np.full(len(Vg), h0)
else:                                                 # gradiente 1:3 a lo largo del eje más largo
    eje = np.argmax(np.ptp(Vg, axis=0)); t = (Vg[:, eje] - Vg[:, eje].min()) / np.ptp(Vg[:, eje])
    h = h0 * (0.5 + 1.0 * t)
t0 = time.time()
X, Q, T = remallar_quads_gmsh(Vg, Fg, h)
seg = time.time() - t0
Ft = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]], T]) if len(Q) else T
val = M.validez_topologica(X, Ft, autointersecciones=False)
e = np.linalg.norm(X[Q] - X[np.roll(Q, -1, axis=1)], axis=2)      # 4 aristas por quad
aspecto = e.max(1) / e.min(1)
eje = np.argmax(np.ptp(Vg, axis=0)); tq = (X[Q].mean(1)[:, eje] - Vg[:, eje].min()) / np.ptp(Vg[:, eje])
print("RES " + json.dumps({"id": pid, "campo": campo, "presupuesto": presupuesto, "quads": len(Q), "tris": len(T),
      "error_presupuesto": (len(Q) + len(T) - presupuesto) / presupuesto, "componentes": val["componentes"],
      "no_manifold": val["aristas_no_manifold"], "borde": val["aristas_borde"],
      "e95_vs_densa": M.e95(V, F, X, Ft, 1.0, 100000, 0), "aspecto_q50": float(np.median(aspecto)),
      "aspecto_q95": float(np.quantile(aspecto, .95)), "arista_baja": float(np.median(e[tq < 0.25])),
      "arista_alta": float(np.median(e[tq > 0.75])), "segundos": seg}), flush=True)
