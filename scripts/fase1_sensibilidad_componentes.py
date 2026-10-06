"""C2: componente principal (E-004) sobre el lote de 50 y sensibilidad del umbral de área.

No descarga nada. Escribe metricas/fase1_lote50_v2.csv y metricas/fase1_sensibilidad_componentes.csv;
guarda la componente principal reparada de cada malla en derivados/fase1/lote50/principal/.
"""
import pandas as pd

from piloto import componentes as C
from piloto.io_mallas import RAIZ, cargar_yaml, guardar_ply, rel
from piloto.proxy_quads import medir_proxy

CFG = cargar_yaml("config/fase1.yaml")
CP = CFG["componente_principal"]
N = cargar_yaml("config/metricas.yaml")["n_muestras_e95"]
FM = CFG["filtros_malla"]
DIR = RAIZ / "derivados/fase1/lote50/principal"


def procesar(uid, ruta_glb, dir_out=DIR):
    fila = {"uid": uid}
    try:
        V, F = C.cargar_glb_fusionado(ruta_glb)
        F, limpieza = C.limpiar_caras(V, F)          # antes de medir áreas por componente
        Vp, Fp, cp = C.componente_principal(V, F)
        Vr, Fr, rep = C.reparar_manifold(Vp, Fp, CP["tol_e95_reparacion"], N)
        for k, n in limpieza.items():                # la limpieza previa cuenta como reparación
            rep[k] += n
            rep["reparaciones_total"] += n
        fila.update({"caras_tri_limpias_total": len(F), **cp, "caras_tri_principal_cruda": len(Fp),
                     **{f"rep_{k}": rep[k] for k in C.PASOS_REPARACION}, "rep_total": rep["reparaciones_total"],
                     "e95_reparacion": rep["e95_reparacion"], "manifold_final": rep["manifold"],
                     "aristas_borde_final": rep["aristas_borde"], "reparacion_aceptada": rep["aceptada"],
                     "motivo_reparacion": rep["motivo_rechazo"], "caras_tri_principal": len(Fr)})
        ruta = dir_out / f"{uid}.ply"
        guardar_ply(ruta, Vr, Fr)
        fila["ruta_principal"] = rel(ruta)
    except Exception as e:
        fila["error_v2"] = repr(e)[:300]
    return fila


if __name__ == "__main__":
    v1 = pd.read_csv(RAIZ / "metricas/fase1_lote50.csv")
    filas = [procesar(r.uid, RAIZ / r.ruta) for r in v1.itertuples()]
    d = pd.DataFrame(filas)
    px = medir_proxy({r.uid: RAIZ / r.ruta_principal for r in d.itertuples() if isinstance(r.ruta_principal, str)},
                     RAIZ / "ejecuciones/fase1_lote50/proxy_principal")
    d["caras_poli_principal"] = d["uid"].map(lambda u: px.get(u, {}).get("defecto", {}).get("caras"))
    d["proxy_quads_principal"] = d["uid"].map(lambda u: px.get(u, {}).get("defecto", {}).get("proxy"))
    v2 = v1.merge(d, on="uid", how="left")
    v2.to_csv(RAIZ / "metricas/fase1_lote50_v2.csv", index=False)

    q = CP["proxy_quads_provisional"]
    filas = []
    for nombre, sub in (("las 50", v2), ("no scanned (43)", v2[v2["style"] != "scanned"])):
        for u in CP["umbrales_sensibilidad"]:
            a = sub["area_rel_principal"] >= u
            m = a & sub["reparacion_aceptada"].fillna(False).astype(bool)
            ct = m & sub["caras_tri_principal"].between(FM["caras_min"], FM["caras_max"])
            cpoli = m & sub["caras_poli_principal"].between(FM["caras_min"], FM["caras_max"])
            px_ok = sub["proxy_quads_principal"] > q
            filas.append({"subconjunto": nombre, "n": len(sub), "umbral_area": u, "pasan_area": int(a.sum()),
                          "+manifold_o_reparable": int(m.sum()),
                          "+caras_tri_1k_30k": int(ct.sum()), "+caras_tri_y_proxy": int((ct & px_ok).sum()),
                          "+caras_poli_1k_30k": int(cpoli.sum()), "+caras_poli_y_proxy": int((cpoli & px_ok).sum())})
    s = pd.DataFrame(filas)
    s.to_csv(RAIZ / "metricas/fase1_sensibilidad_componentes.csv", index=False)
    print(s.to_string(index=False))
    print(v2["area_rel_principal"].describe().to_string())
    print("reparadas:", int((v2["rep_total"] > 0).sum()), "| rechazadas por reparación:",
          v2.loc[~v2["reparacion_aceptada"].fillna(False).astype(bool), "motivo_reparacion"].value_counts().to_dict())
    print(v2[[f"rep_{k}" for k in C.PASOS_REPARACION]].agg(["sum", lambda x: (x > 0).sum()]).to_string())
    print(v2[["uid", "style", "componentes_y", "area_rel_principal", "caras_tri_principal", "caras_poli_principal",
              "proxy_quads_principal", "rep_total", "e95_reparacion", "manifold_final"]].to_string(index=False))
