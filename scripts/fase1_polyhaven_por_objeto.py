"""E-006, variante informativa: Poly Haven tratando cada OBJETO de malla del .blend como una malla aparte.

Escribe metricas/fase1_polyhaven_por_objeto.csv y ..._resumen.json. No sustituye a fase1_fuentes_quads.csv.
"""
import json

import pandas as pd

from piloto import estadistica as E
from piloto import poligonal as P
from piloto.io_mallas import RAIZ, cargar_yaml

FM = cargar_yaml("config/fase1_fuentes_quads.yaml")["filtros_malla"]
N = cargar_yaml("config/metricas.yaml")["n_muestras_e95"]
DIR = RAIZ / "derivados/fase1/fuentes_quads/polyhaven_por_objeto"

man = pd.read_csv(RAIZ / "grupos/fuentes_quads_manifiesto.csv")
man = man[(man["fuente"] == "polyhaven") & man["ruta"].notna()]
ids, imp = man["id"].tolist(), {}
lista = {r.id: {"ruta": RAIZ / r.ruta, "salida": DIR / r.id, "por_objeto": True} for r in man.itertuples()}
for i in range(0, len(ids), 40):
    imp.update(P.importar_con_blender({k: lista[k] for k in ids[i:i + 40]},
                                      RAIZ / f"ejecuciones/fase1_fuentes/ph_obj_tanda_{i // 40:02d}"))
filas = []
for aid in ids:
    for nombre, o in imp.get(aid, {}).get("objetos", {}).items():
        fila = {"activo": aid, "id": f"{aid}__{nombre}", "caras_archivo": o["caras"],
                "modificadores": ";".join(o["modificadores"])}
        try:
            a = P.analizar(*P.leer_obj_poligonal(DIR / aid / f"{nombre}.obj"), FM["umbral_area_principal"],
                           FM["tol_e95_reparacion"], N)
            a.pop("_V", None), a.pop("_caras", None)
            fila.update(a)
        except Exception as e:
            fila["error"] = repr(e)[:300]
        fila["motivo_rechazo"] = P.motivo_rechazo(fila, FM)
        fila["pasa"] = fila["motivo_rechazo"] == ""
        filas.append(fila)
df = pd.DataFrame(filas)
df.to_csv(RAIZ / "metricas/fase1_polyhaven_por_objeto.csv", index=False)
k, n = int(df["pasa"].sum()), len(df)
res = {"objetos": n, "activos": int(df["activo"].nunique()), "objetos_que_pasan": k, "ic95_wilson": E.wilson(k, n),
       "activos_con_al_menos_uno": int(df[df["pasa"]]["activo"].nunique()),
       "motivos_rechazo": df.loc[~df["pasa"], "motivo_rechazo"].str.replace(r"^error:.*", "error de lectura", regex=True)
       .value_counts().to_dict()}
(RAIZ / "metricas/fase1_polyhaven_por_objeto_resumen.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
print(json.dumps(res, indent=1, ensure_ascii=False))
