"""E-006: lee las fuentes con quads conservados SIN triangular y aplica los filtros del protocolo.

Escribe metricas/fase1_fuentes_quads.csv (una fila por malla), metricas/fase1_fuentes_quads_resumen.json
y guarda la componente principal poligonal de cada malla en derivados/fase1/fuentes_quads/.
"""
import json

import numpy as np
import pandas as pd

from piloto import estadistica as E
from piloto import poligonal as P
from piloto.io_mallas import RAIZ, cargar_yaml

CFG = cargar_yaml("config/fase1_fuentes_quads.yaml")
FM = CFG["filtros_malla"]
N = cargar_yaml("config/metricas.yaml")["n_muestras_e95"]
DIR = RAIZ / "derivados/fase1/fuentes_quads"


def guardar_obj_poligonal(ruta, V, caras):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w") as f:
        np.savetxt(f, V, fmt="v %.17g %.17g %.17g")
        for c in caras:
            f.write("f " + " ".join(str(int(i) + 1) for i in c) + "\n")


def main():
    man = pd.read_csv(RAIZ / "grupos/fuentes_quads_manifiesto.csv")
    man = man[man["ruta"].notna()]
    lista = {}
    for r in man.itertuples():
        if r.fuente == "human_base_meshes":
            lista[r.id] = {"ruta": RAIZ / r.ruta, "salida": DIR / "importado" / r.id, "por_objeto": True}
        else:
            lista[r.id] = {"ruta": RAIZ / r.ruta, "salida": DIR / "importado" / f"{r.id}.obj"}
    lotes, ids = {}, list(lista)
    for i in range(0, len(ids), 40):       # por tandas: un archivo problemático no tumba todo
        lotes.update(P.importar_con_blender({k: lista[k] for k in ids[i:i + 40]},
                                            RAIZ / f"ejecuciones/fase1_fuentes/tanda_{i // 40:02d}"))
    filas = []
    for r in man.itertuples():
        imp = lotes.get(r.id, {"error": "Blender no devolvió resultado"})
        base = {"id": r.id, "fuente": r.fuente, "licencia": r.licencia, "autor": r.autor, "url": r.url,
                "sha256_origen": r.sha256, "categorias": getattr(r, "categorias", None)}
        if "objetos" in imp:
            unidades = [(f"{r.id}_{n}", DIR / "importado" / r.id / f"{n}.obj", o) for n, o in imp["objetos"].items()]
        else:
            unidades = [(r.id, DIR / "importado" / f"{r.id}.obj", imp)]
        for uid, ruta_obj, o in unidades:
            fila = {**base, "id": uid, "caras_archivo": o.get("caras"), "quads_archivo": o.get("quads"),
                    "tris_archivo": o.get("tris"), "ngons_archivo": o.get("ngons"),
                    "objetos_malla": o.get("objetos_malla", 1), "modificadores": ";".join(o.get("modificadores", []))}
            if "error" in o:
                fila["error"] = o["error"]
            else:
                try:
                    V, caras = P.leer_obj_poligonal(ruta_obj)
                    a = P.analizar(V, caras, FM["umbral_area_principal"], FM["tol_e95_reparacion"], N)
                    Vp, cp = a.pop("_V", None), a.pop("_caras", None)
                    fila.update(a)
                    if Vp is not None:
                        guardar_obj_poligonal(DIR / "principal" / f"{uid}.obj", Vp, cp)
                except Exception as e:
                    fila["error"] = repr(e)[:300]
            fila["motivo_rechazo"] = P.motivo_rechazo(fila, FM)
            fila["pasa"] = fila["motivo_rechazo"] == ""
            filas.append(fila)
    df = pd.DataFrame(filas)
    df.to_csv(RAIZ / "metricas/fase1_fuentes_quads.csv", index=False)
    resumir(df)


def resumir(df):
    res = {"filtros": FM, "por_fuente": {}}
    for fuente, g in df.groupby("fuente"):
        ok = g[g["error"].isna()] if "error" in g else g
        k, n = int(g["pasa"].sum()), len(g)
        lo, hi = E.wilson(k, n)
        q = ok["prop_quads_principal"]
        res["por_fuente"][fuente] = {
            "n": n, "errores": int(n - len(ok)), "pasan_todo": k, "rendimiento": k / n, "ic95_wilson": [lo, hi],
            "motivos_rechazo": g.loc[~g["pasa"], "motivo_rechazo"].str.replace(r"^error:.*", "error de lectura", regex=True)
            .value_counts().to_dict(),
            "prop_quads_cuantiles": q.quantile([0, .25, .5, .75, 1]).round(4).to_dict(),
            "prop_quads_mayor_0.8": int((q > FM["proporcion_quads_min"]).sum()),
            "area_principal_cuantiles": ok["area_rel_principal"].quantile([0, .25, .5, .75, 1]).round(4).to_dict(),
            "area_principal_ok": int((ok["area_rel_principal"] >= FM["umbral_area_principal"]).sum()),
            "caras_principal_cuantiles": ok["caras_principal"].quantile([0, .25, .5, .75, 1]).to_dict(),
            "caras_en_rango": int(ok["caras_principal"].between(FM["caras_min"], FM["caras_max"]).sum()),
            "reparacion_aceptada": int(ok["reparacion_aceptada"].sum()),
            "con_modificadores": int((ok["modificadores"].fillna("") != "").sum()),
        }
    (RAIZ / "metricas/fase1_fuentes_quads_resumen.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "resumir":
        resumir(pd.read_csv(RAIZ / "metricas/fase1_fuentes_quads.csv"))
    else:
        main()
