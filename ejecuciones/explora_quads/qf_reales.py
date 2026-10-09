"""Exploración E-008b: QuadriFlow modificado sobre piezas reales (una pieza por proceso)."""
import json, sys
import numpy as np
from piloto import metricas as M
from piloto.io_mallas import RAIZ, cargar_malla
from piloto.mallas_prueba import decimar_qem
from piloto.poligonal import _abanico
from piloto.remallado_quads import remallar_quads_quadriflow

pid, presupuesto, campo = sys.argv[1], int(sys.argv[2]), sys.argv[3]
V, F = cargar_malla(RAIZ / f"derivados/densas/{pid}.ply")
Vg, Fg = decimar_qem(V, F, 40000)
eje = np.argmax(np.ptp(Vg, axis=0)); t = (Vg[:, eje] - Vg[:, eje].min()) / np.ptp(Vg[:, eje])
esc = {"original": None, "uniforme": np.ones(len(Vg)), "gradiente": 0.5 + 1.0 * t}[campo]
res = {"id": pid, "campo": campo, "presupuesto": presupuesto}
try:
    X, pol, info = remallar_quads_quadriflow(Vg, Fg, presupuesto, esc, limite_s=240)
    lados = np.array([len(c) for c in pol]); Q = np.array([c for c in pol if len(c) == 4])
    Ft, _ = _abanico(pol)
    val = M.validez_topologica(X, Ft, autointersecciones=False)
    e = np.linalg.norm(X[Q] - X[np.roll(Q, -1, axis=1)], axis=2); asp = e.max(1) / np.maximum(e.min(1), 1e-12)
    tq = (X[Q].mean(1)[:, eje] - Vg[:, eje].min()) / np.ptp(Vg[:, eje])
    valencia = np.unique(Q, return_counts=True)[1]
    res.update({"caras": len(pol), "quads": int((lados == 4).sum()), "otras": int((lados != 4).sum()),
                "error_presupuesto": (len(pol) - presupuesto) / presupuesto, "componentes": val["componentes"],
                "no_manifold": val["aristas_no_manifold"], "borde": val["aristas_borde"], "degeneradas": val["caras_degeneradas"],
                "e95_vs_densa": M.e95(V, F, X, Ft, 1.0, 100000, 0), "aspecto_q50": float(np.median(asp)),
                "aspecto_q95": float(np.quantile(asp, .95)), "arista_baja": float(np.median(e[tq < 0.25])),
                "arista_alta": float(np.median(e[tq > 0.75])), "vertices_regulares": float((valencia == 4).mean()),
                "segundos": info["segundos"]})
except Exception as ex:
    res["fallo"] = str(ex)[:120]
print("RES " + json.dumps(res), flush=True)
