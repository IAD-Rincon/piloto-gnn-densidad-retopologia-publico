"""C6: repetibilidad de E95 con mallas reales (malla densa vs. su decimación QEM al 10 %).

Selección fijada antes de medir: en train, la pieza con mayor fracción de aristas vivas (diedro > 60° en la malla
del artista) de cada fuente. N ∈ {10k, 100k, 500k} × 10 semillas.
Escribe metricas/fase1_repetibilidad_reales.csv y ..._resumen.csv
"""
import time

import numpy as np
import pandas as pd
import trimesh

from piloto import metricas as M
from piloto import poligonal as P
from piloto.io_mallas import RAIZ, cargar_malla
from piloto.mallas_prueba import decimar_qem

NS, SEMILLAS, UMBRAL = [10_000, 100_000, 500_000], list(range(10)), 1.0


def frac_aristas_vivas(pid):
    V, caras = P.leer_obj_poligonal(RAIZ / f"referencias/man_proxy/{pid}.obj")
    F, _ = P._abanico(caras)
    ang = trimesh.Trimesh(V, F, process=False).face_adjacency_angles
    return float((ang > np.radians(60)).mean()) if len(ang) else 0.0


tr = pd.read_csv(RAIZ / "particiones/train.csv")
tr["frac_vivas"] = [frac_aristas_vivas(i) for i in tr["id"]]
sel = tr.sort_values(["frac_vivas", "id"], ascending=[False, True]).groupby("fuente").head(1)
filas = []
for r in sel.itertuples():
    V, F = cargar_malla(RAIZ / r.ruta_densa)
    Vd, Fd = decimar_qem(V, F, len(F) // 10)
    diag = M.diagonal_caja(V)
    for n in NS:
        for s in SEMILLAS:
            t0 = time.perf_counter()
            f = M.fidelidad(V, F, Vd, Fd, diag, n, s)
            filas.append({"id": r.id, "fuente": r.fuente, "frac_aristas_vivas": r.frac_vivas, "tri_densa": len(F),
                          "tri_qem": len(Fd), "n_muestras": n, "semilla": s, "e95": f["e95"], "chamfer": f["chamfer"],
                          "segundos": time.perf_counter() - t0})
df = pd.DataFrame(filas)
df.to_csv(RAIZ / "metricas/fase1_repetibilidad_reales.csv", index=False)
res = df.groupby(["id", "fuente", "n_muestras"]).agg(e95_media=("e95", "mean"), e95_s=("e95", lambda x: x.std(ddof=1)),
                                                      segundos_media=("segundos", "mean"), n=("e95", "size")).reset_index()
res["e95_cv_pct"] = 100 * res["e95_s"] / res["e95_media"]
ref = res[res["n_muestras"] == 500_000].set_index("id")["e95_media"]
res["sesgo_rel_pct"] = 100 * (res["e95_media"] - res["id"].map(ref)) / res["id"].map(ref)
res["supera_1pct"] = res["e95_cv_pct"] > UMBRAL
res.to_csv(RAIZ / "metricas/fase1_repetibilidad_reales_resumen.csv", index=False)
print(sel[["id", "fuente", "frac_vivas", "caras"]].to_string(index=False))
print(res.to_string(index=False))
