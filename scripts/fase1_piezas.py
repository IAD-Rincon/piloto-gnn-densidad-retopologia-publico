"""E-006 + E-007: construye el conjunto de PIEZAS (componentes conexas con quads conservados).

Fuentes: Poly Haven y Human Base Meshes (ya importadas) + Objaverse-XL/GitHub, que se descarga por tandas
en un orden fijo hasta alcanzar la meta de piezas o el tope de archivos.

Escribe:
  grupos/xl_descargas.csv            un renglón por archivo de Objaverse-XL intentado (hash, licencia, estado)
  metricas/fase1_piezas_archivos.csv un renglón por archivo procesado (conteo de piezas por motivo)
  grupos/piezas.csv                  un renglón por pieza con caras en rango (pase o no)
  derivados/fase1/piezas/<id>.obj    piezas aceptadas, poligonales
"""
import json
import sys
import time
import urllib.parse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from piloto import poligonal as P
from piloto.io_mallas import RAIZ, cargar_yaml, rel, sha256

CFG = cargar_yaml("config/fase1_fuentes_quads.yaml")
FP = CFG["piezas"]
N = cargar_yaml("config/metricas.yaml")["n_muestras_e95"]
DIR = RAIZ / "derivados/fase1"
ORIG_XL = RAIZ / "originales/objaverse_xl_github"


def procesar_archivo(arg):
    """Separa un OBJ poligonal en piezas y evalúa cada una. Devuelve (resumen del archivo, filas de piezas)."""
    src_id, ruta_obj = arg
    resumen = {"id_origen": src_id}
    filas = []
    try:
        V, caras = P.leer_obj_poligonal(ruta_obj)
        piezas, info = P.separar_piezas(V, caras)
        resumen.update(info)
        motivos = Counter()
        for k, (Vc, cc) in enumerate(piezas):
            if len(cc) < FP["caras_min"] or len(cc) > FP["caras_max"]:
                motivos["número de caras"] += 1
                continue
            r = P.evaluar_pieza(Vc, cc, FP, N)
            motivos[r["motivo_rechazo"] or "pasa"] += 1
            pid = f"{src_id}__p{k:04d}"
            if r["pasa"]:
                P.guardar_obj_poligonal(DIR / "piezas" / f"{pid}.obj", Vc, cc)
            filas.append({"id": pid, "id_origen": src_id, **r})
        resumen.update({f"piezas_{m}": n for m, n in motivos.items()})
    except Exception as e:
        resumen["error"] = repr(e)[:300]
    return resumen, filas


def procesar(pares):
    res, filas = [], []
    with ProcessPoolExecutor(12) as ex:
        for r, f in ex.map(procesar_archivo, pares, chunksize=4):
            res.append(r)
            filas += f
    return res, filas


def descargar_xl(lote):
    from fase1_fuentes_descarga import bajar

    def uno(r):
        partes = r.fileIdentifier.replace("https://github.com/", "").split("/")
        usuario, repo, commit, ruta = partes[0], partes[1], partes[3], "/".join(partes[4:])
        url = f"https://raw.githubusercontent.com/{usuario}/{repo}/{commit}/" + urllib.parse.quote(ruta)
        destino = ORIG_XL / f"{r.sha256}.{r.fileType}"
        fila = {"id": f"xl_{r.sha256[:16]}", "fuente": "objaverse_xl_github", "licencia": r.license, "autor": usuario,
                "repositorio": f"{usuario}/{repo}", "url": r.fileIdentifier, "tipo": r.fileType,
                "sha256_anotado": r.sha256, "estado": bajar(url, destino, bytes_max=FP["objaverse_xl"]["bytes_max"])}
        if destino.exists():
            h = sha256(destino)
            fila.update({"ruta": rel(destino), "sha256": h, "bytes": destino.stat().st_size, "hash_coincide": h == r.sha256})
        return fila

    with ThreadPoolExecutor(16) as ex:
        return list(ex.map(uno, lote.itertuples()))


def convertir_fbx(filas, etiqueta):
    """FBX → OBJ poligonal con Blender, en paralelo. Los .obj se leen directamente."""
    pend = {f["id"]: {"ruta": RAIZ / f["ruta"], "salida": DIR / "xl_importado" / f"{f['id']}.obj"}
            for f in filas if f.get("ruta") and f["tipo"] == "fbx"}
    ids = list(pend)
    tandas = [{k: pend[k] for k in ids[i:i + 60]} for i in range(0, len(ids), 60)]
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda t: P.importar_con_blender(t[1], RAIZ / f"ejecuciones/fase1_piezas/{etiqueta}_fbx_{t[0]:03d}"),
                    enumerate(tandas)))
    pares = []
    for f in filas:
        if not f.get("ruta"):
            continue
        ruta = RAIZ / f["ruta"] if f["tipo"] == "obj" else DIR / "xl_importado" / f"{f['id']}.obj"
        if ruta.exists():
            pares.append((f["id"], ruta))
    return pares


def main():
    t0 = time.perf_counter()
    res, filas = [], []
    # ---- fuentes ya importadas (Poly Haven por activo; Human Base Meshes por objeto)
    imp = DIR / "fuentes_quads/importado"
    pares = [(p.stem, p) for p in sorted(imp.glob("ph_*.obj"))]
    pares += [(f"hbm_{p.stem}", p) for p in sorted((imp / "hbm").glob("*.obj"))]
    r, f = procesar(pares)
    res += r
    filas += f
    n_fijas = sum(x["pasa"] for x in filas)
    print(f"Poly Haven + HBM: {len(pares)} archivos, {n_fijas} piezas aceptadas ({time.perf_counter() - t0:.0f} s)", flush=True)

    # ---- Objaverse-XL / GitHub por tandas
    import objaverse.xl as oxl

    cx, c0 = FP["objaverse_xl"], CFG["objaverse_xl_github"]
    ann = oxl.get_annotations(download_dir=str(RAIZ / "originales/objaverse_xl"))
    pool = ann[(ann["source"] == "github") & ann["fileType"].isin(c0["tipos"]) & ann["license"].isin(c0["licencias"])]
    pool = pool.sort_values("sha256").sample(frac=1.0, random_state=cx["semilla_orden"]).reset_index(drop=True)
    descargas, i, vistos = [], 0, set()
    while i < cx["tope_archivos"]:
        lote = pool.iloc[i:i + cx["tanda"]]
        i += len(lote)
        d = descargar_xl(lote)
        descargas += d
        nuevos = [x for x in d if x.get("ruta") and x["sha256"] not in vistos]   # sin archivos repetidos byte a byte
        vistos |= {x["sha256"] for x in nuevos}
        r, f = procesar(convertir_fbx(nuevos, f"t{i:06d}"))
        res += r
        filas += f
        n = sum(x["pasa"] for x in filas)
        print(f"XL: {i} archivos intentados, {sum(1 for x in descargas if x.get('ruta'))} descargados, "
              f"{n} piezas aceptadas en total ({time.perf_counter() - t0:.0f} s)", flush=True)
        pd.DataFrame(descargas).to_csv(RAIZ / "grupos/xl_descargas.csv", index=False)
        pd.DataFrame(res).to_csv(RAIZ / "metricas/fase1_piezas_archivos.csv", index=False)
        pd.DataFrame(filas).to_csv(RAIZ / "grupos/piezas.csv", index=False)
        if n >= cx["meta_piezas"]:
            break
    (RAIZ / "metricas/fase1_piezas_tiempos.json").write_text(json.dumps(
        {"segundos_total": time.perf_counter() - t0, "archivos_xl_intentados": i, "piezas_aceptadas": n,
         "piezas_poly_haven_hbm": n_fijas}, indent=1))


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    main()
