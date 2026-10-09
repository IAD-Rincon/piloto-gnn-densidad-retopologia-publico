"""Fase 1, paso 5: grupos de identidad y particiones por grupo (70/15/15).

Escribe grupos/identidad.csv, particiones/{train,val,test_proxy}.csv, metricas/fase1_particiones_resumen.json.
"""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from piloto import grupos as G
from piloto import poligonal as P
from piloto.io_mallas import RAIZ, cargar_yaml

CFG = cargar_yaml("config/fase1_densa.yaml")
CG = CFG["grupos"]


def d2(pid):
    V, caras = P.leer_obj_poligonal(RAIZ / f"referencias/man_proxy/{pid}.obj")
    F, _ = P._abanico(caras)
    return G.descriptor_d2(V, F, CG["descriptor_muestras"], CG["descriptor_bins"], CG["descriptor_semilla"])


if __name__ == "__main__":
    densas = pd.read_csv(RAIZ / "grupos/piezas_densas.csv")
    piezas = pd.read_csv(RAIZ / "grupos/piezas.csv").set_index("id")
    man = pd.read_csv(RAIZ / "grupos/fuentes_quads_manifiesto.csv").set_index("id")
    xl = pd.read_csv(RAIZ / "grupos/xl_descargas.csv").drop_duplicates("id").set_index("id")
    u = densas[densas["usable"]].copy()
    u["id_origen"] = u["id"].map(piezas["id_origen"])

    def procedencia(o):
        if o.startswith("ph_"):
            r = man.loc[o]
            return "polyhaven", r["licencia"], r["autor"], r["url"], r["sha256"]
        if o.startswith("hbm_"):
            r = man.loc["hbm"]
            return "human_base_meshes", r["licencia"], r["autor"], r["url"], r["sha256"]
        r = xl.loc[o]
        return "objaverse_xl_github", r["licencia"], r["autor"], r["url"], r["sha256"]

    u[["fuente", "licencia", "autor", "url_origen", "sha256_origen"]] = [procedencia(o) for o in u["id_origen"]]
    ids = u["id"].tolist()
    claves = {}
    for r in u.itertuples():
        autores = [a.strip() for a in str(r.autor).split(";")] if r.fuente == "polyhaven" else [str(r.autor)]
        claves[r.id] = {f"archivo:{r.sha256_origen}"} | {f"autor:{r.fuente}:{a}" for a in autores}

    with ProcessPoolExecutor(12) as ex:
        D = np.array(list(ex.map(d2, ids, chunksize=8)))
    dist = np.abs(D[:, None, :] - D[None, :, :]).sum(axis=2)
    ii, jj = np.where(np.triu(dist < CG["umbral_casi_duplicado"], k=1))
    pares = [(ids[a], ids[b]) for a, b in zip(ii, jj)]
    solo_proc = G.agrupar(ids, claves, [])
    grupo = G.agrupar(ids, claves, pares)
    part = G.particionar(grupo, CFG["particiones"], CFG["semilla_particion"])
    u["grupo"] = u["id"].map(grupo)
    u["particion"] = u["id"].map(part)
    for c in ("caras", "quads", "tris", "ngons", "prop_quads", "vertices", "aristas_borde"):
        u[c] = u["id"].map(piezas[c])
    cols = ["id", "grupo", "particion", "fuente", "licencia", "autor", "url_origen", "sha256_origen", "id_origen",
            "caras", "quads", "tris", "ngons", "prop_quads", "vertices", "aristas_borde", "diagonal_original",
            "ruta_artista", "sha256_artista", "ruta_densa", "sha256_densa", "tri_densa", "voxel", "iteraciones_voxel",
            "e95_densa_artista", "chamfer_densa_artista"]
    u = u[cols].sort_values("id")
    u.to_csv(RAIZ / "grupos/identidad.csv", index=False)
    for p in CFG["particiones"]:
        u[u["particion"] == p].to_csv(RAIZ / f"particiones/{p}.csv", index=False)

    fuga = int((u.groupby("grupo")["particion"].nunique() > 1).sum())
    tam = u.groupby("grupo").size()
    res = {"piezas": len(u), "grupos": int(u["grupo"].nunique()),
           "grupos_solo_procedencia": int(len(set(solo_proc.values()))),
           "pares_casi_duplicados": len(pares),
           "piezas_en_algun_par_duplicado": int(len({x for p in pares for x in p})),
           "grupos_fusionados_por_duplicados": int(len(set(solo_proc.values())) - u["grupo"].nunique()),
           "tamano_grupo": {"max": int(tam.max()), "mediana": float(tam.median()), "de_1": int((tam == 1).sum())},
           "grupos_en_mas_de_una_particion": fuga,
           "por_particion": {p: {"piezas": int((u["particion"] == p).sum()), "grupos": int(u[u["particion"] == p]["grupo"].nunique()),
                                 "fraccion": float((u["particion"] == p).mean()),
                                 "por_fuente": u[u["particion"] == p]["fuente"].value_counts().to_dict(),
                                 "caras_mediana": float(u[u["particion"] == p]["caras"].median()),
                                 "prop_quads_media": float(u[u["particion"] == p]["prop_quads"].mean()),
                                 "e95_densa_artista_mediana": float(u[u["particion"] == p]["e95_densa_artista"].median())}
                             for p in CFG["particiones"]},
           "licencias": u["licencia"].value_counts().to_dict(), "fuentes": u["fuente"].value_counts().to_dict()}
    assert fuga == 0, "fuga: un grupo quedó en más de una partición"
    (RAIZ / "metricas/fase1_particiones_resumen.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print(json.dumps(res, indent=1, ensure_ascii=False))
    print(tam.sort_values(ascending=False).head(8).to_string())
