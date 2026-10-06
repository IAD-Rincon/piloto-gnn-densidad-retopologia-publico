"""Fase 1a: embudo previo a la descarga y lote piloto de 50 mallas.

Escribe: grupos/candidatos_anotacion.csv.gz, metricas/fase1_embudo_previo.csv,
metricas/fase1_lote50.csv, metricas/fase1_lote50_resumen.json.
"""
import json
import struct
import subprocess
import time
from collections import Counter

import numpy as np
import pandas as pd
import trimesh

from piloto import metricas as M
from piloto.datos import cargar_objaverse_pp, cargar_tabla_objaverse, descargar_glbs
from piloto.io_mallas import RAIZ, cargar_yaml, entorno, rel, sha256

CFG = cargar_yaml("config/fase1.yaml")
MET = RAIZ / "metricas"


def embudo():
    f = CFG["filtros_anotacion"]
    pp, ov = cargar_objaverse_pp(), cargar_tabla_objaverse()
    pasos = [("Objaverse 1.0 (anotaciones)", len(ov)), ("Objaverse++ (anotados)", len(pp))]
    df = pp.merge(ov, on="uid", how="inner")
    pasos.append(("en ambas tablas", len(df)))
    df = df[df["score"] >= f["score_min"]]
    pasos.append((f"calidad: score >= {f['score_min']}", len(df)))
    for c in f["excluir"]:
        df = df[~df[c]]
        pasos.append((f"sin {c}", len(df)))
    df = df[df["licencia"].isin(f["licencias"])]
    pasos.append((f"licencia en {f['licencias']}", len(df)))
    df = df[df["caras_meta"].between(f["caras_meta_min"], f["caras_meta_max"])]
    pasos.append((f"prefiltro caras_meta en [{f['caras_meta_min']}, {f['caras_meta_max']}]", len(df)))
    pd.DataFrame(pasos, columns=["filtro", "n"]).to_csv(MET / "fase1_embudo_previo.csv", index=False)
    df = df.sort_values("uid").reset_index(drop=True)
    df.to_csv(RAIZ / "grupos" / "candidatos_anotacion.csv.gz", index=False)
    print(pd.DataFrame(pasos, columns=["filtro", "n"]).to_string(index=False))
    return df


def modos_glb(ruta):
    """Cuenta los modos de primitiva del JSON del GLB (4 = TRIANGLES)."""
    with open(ruta, "rb") as fh:
        fh.read(12)
        n, _ = struct.unpack("<I4s", fh.read(8))
        g = json.loads(fh.read(n))
    return Counter(p.get("mode", 4) for m in g.get("meshes", []) for p in m["primitives"])


def analizar(uid, ruta):
    fila = {"uid": uid, "ruta": rel(ruta), "sha256": sha256(ruta), "bytes": ruta.stat().st_size}
    try:
        modos = modos_glb(ruta)
        fila["primitivas"] = sum(modos.values())
        fila["primitivas_no_triangulo"] = sum(v for k, v in modos.items() if k != 4)
        esc = trimesh.load(ruta, force="scene", process=False)
        fila["geometrias"] = len(esc.geometry)
        m = esc.to_mesh() if hasattr(esc, "to_mesh") else esc.dump(concatenate=True)
        fila["caras_crudas"], fila["vertices_crudos"] = len(m.faces), len(m.vertices)
        m.merge_vertices(merge_tex=True, merge_norm=True)
        V, F = np.asarray(m.vertices, float), np.asarray(m.faces, np.int64)
        fila["vertices_fusionados"] = len(V)
        fila.update(M.validez_topologica(V, F, autointersecciones=False))
        fila["cerrada"] = fila["aristas_borde"] == 0 and fila["aristas_no_manifold"] == 0
    except Exception as e:
        fila["error"] = repr(e)[:300]
    return fila


if __name__ == "__main__":
    cand = embudo()
    lp = CFG["lote_piloto"]
    lote = cand.sample(n=lp["n"], random_state=lp["semilla"])["uid"].tolist()
    t0 = time.perf_counter()
    rutas = descargar_glbs(lote)
    t_desc = time.perf_counter() - t0
    filas = [analizar(u, rutas[u]) if u in rutas else {"uid": u, "error": "descarga fallida"} for u in lote]
    df = pd.DataFrame(filas)

    tmp = RAIZ / "ejecuciones" / "fase1_lote50"
    tmp.mkdir(parents=True, exist_ok=True)
    (tmp / "lista.json").write_text(json.dumps({u: str(rutas[u]) for u in lote if u in rutas}))
    p = subprocess.run([entorno()["blender"], "-b", "--python", str(RAIZ / "src/blender/quads_proxy.py"), "--",
                        str(tmp / "lista.json"), str(tmp / "quads_proxy.json")], capture_output=True, text=True)
    (tmp / "blender.log").write_text(p.stdout + p.stderr)
    q = pd.DataFrame.from_dict(json.loads((tmp / "quads_proxy.json").read_text()), orient="index")
    q["prop_quads_proxy"] = q["quads_tras_tris2quads"] / q["caras_tras_tris2quads"]
    df = df.merge(q.rename(columns={"error": "error_blender"}), left_on="uid", right_index=True, how="left")
    df = df.merge(cand[["uid", "nombre", "licencia", "autor_usuario", "score", "style", "density", "is_figure",
                        "caras_meta"]], on="uid")
    df.to_csv(MET / "fase1_lote50.csv", index=False)

    ok = df[df.get("error").isna()] if "error" in df else df
    res = {
        "n_lote": len(df), "descargados": int(df["sha256"].notna().sum()), "segundos_descarga": t_desc,
        "errores_lectura": int(len(df) - len(ok)),
        "glb_con_primitivas_no_triangulo": int((ok["primitivas_no_triangulo"] > 0).sum()),
        "tri_importados_frac": float(ok["tri_importados"].sum() / ok["caras_importadas"].sum()),
        "una_componente": int((ok["componentes"] == 1).sum()),
        "cerradas_manifold": int(ok["cerrada"].sum()),
        "una_componente_y_cerrada": int(((ok["componentes"] == 1) & ok["cerrada"]).sum()),
        "prop_quads_proxy_cuantiles": ok["prop_quads_proxy"].quantile([0, .25, .5, .75, 1]).round(4).to_dict(),
        "prop_quads_proxy_mayor_0.8": int((ok["prop_quads_proxy"] > 0.8).sum()),
        "pasan_todo_con_proxy": int(((ok["componentes"] == 1) & (ok["prop_quads_proxy"] > 0.8)
                                     & ok["caras_tras_tris2quads"].between(1000, 30000)).sum()),
        "componentes_cuantiles": ok["componentes"].quantile([0, .25, .5, .75, 1]).to_dict(),
        "caras_crudas_cuantiles": ok["caras_crudas"].quantile([0, .25, .5, .75, 1]).to_dict(),
        "licencias": ok["licencia"].value_counts().to_dict(), "estilo": ok["style"].value_counts().to_dict(),
        "is_figure": int(ok["is_figure"].sum()),
    }
    (MET / "fase1_lote50_resumen.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))
    print(ok[["uid", "caras_crudas", "geometrias", "componentes", "aristas_borde", "aristas_no_manifold",
              "prop_quads_proxy", "style"]].to_string(index=False))
