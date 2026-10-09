import sys, time, json
import numpy as np
from piloto import metricas as M
from piloto.io_mallas import RAIZ, cargar_malla
from piloto.mallas_prueba import decimar_qem
from piloto.remallado_quads import remallar_quads_gmsh
pid, ang, rec = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
V, F = cargar_malla(RAIZ / f"derivados/densas/{pid}.ply")
Vg, Fg = decimar_qem(V, F, 40000)
h = np.full(len(Vg), np.sqrt(M.areas_caras(Vg, Fg).sum() / 5000))
t = time.time()
try:
    X, Q, T = remallar_quads_gmsh(Vg, Fg, h, 8, rec, ang)
    Ft = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]], T])
    v = M.validez_topologica(X, Ft, autointersecciones=False)
    print("RES", pid[:22], ang, rec, "quads", len(Q), "tris", len(T), "comp", v["componentes"], "nm", v["aristas_no_manifold"],
          "borde", v["aristas_borde"], "e95", round(M.e95(V, F, X, Ft, 1.0, 100000, 0), 4), f"{time.time()-t:.1f}s", flush=True)
except Exception as e:
    print("RES", pid[:22], ang, rec, "FALLO", str(e)[:60], flush=True)
