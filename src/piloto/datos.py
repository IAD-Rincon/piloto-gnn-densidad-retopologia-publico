"""Fase 1: anotaciones de Objaverse 1.0 / Objaverse++ y filtros previos a la descarga."""
from __future__ import annotations

import os

import pandas as pd

from .io_mallas import RAIZ

CACHE_OBJAVERSE = RAIZ / "originales" / "objaverse_cache"
ANOT_PP = RAIZ / "originales" / "anotaciones" / "annotated_800k.json"
TABLA_OBJAVERSE = RAIZ / "originales" / "anotaciones" / "objaverse_v1_metadatos.csv.gz"


def objaverse_local():
    """Módulo objaverse con la caché dentro de originales/ (no en ~/.objaverse)."""
    import objaverse

    objaverse.BASE_PATH = str(CACHE_OBJAVERSE)
    objaverse._VERSIONED_PATH = os.path.join(str(CACHE_OBJAVERSE), "hf-objaverse-v1")
    return objaverse


def cargar_objaverse_pp() -> pd.DataFrame:
    df = pd.read_json(ANOT_PP).rename(columns={"UID": "uid"})
    for c in ("is_multi_object", "is_scene", "is_figure", "is_transparent", "is_single_color"):
        df[c] = df[c].map({"true": True, "false": False})
    return df


def construir_tabla_objaverse() -> pd.DataFrame:
    """Descarga todas las anotaciones de Objaverse 1.0 y guarda una tabla compacta."""
    ov = objaverse_local()
    ann = ov.load_annotations(ov.load_uids())
    filas = []
    for uid, a in ann.items():
        u, glb = a.get("user") or {}, (a.get("archives") or {}).get("glb") or {}
        filas.append({
            "uid": uid, "nombre": a.get("name"), "licencia": a.get("license"),
            "autor_uid": u.get("uid"), "autor_usuario": u.get("username"), "autor_nombre": u.get("displayName"),
            "url": a.get("viewerUrl"), "caras_meta": a.get("faceCount"), "vertices_meta": a.get("vertexCount"),
            "caras_glb_meta": glb.get("faceCount"), "bytes_glb_meta": glb.get("size"),
            "animaciones": a.get("animationCount"), "publicado": a.get("publishedAt"),
            "categorias": ";".join(c.get("name", "") for c in a.get("categories") or []),
            "etiquetas": ";".join(t.get("name", "") for t in a.get("tags") or []),
        })
    df = pd.DataFrame(filas)
    df.to_csv(TABLA_OBJAVERSE, index=False)
    return df


def cargar_tabla_objaverse() -> pd.DataFrame:
    return pd.read_csv(TABLA_OBJAVERSE)


def descargar_glbs(uids, hilos: int = 8) -> dict:
    """Descarga los GLB de Objaverse 1.0 a la caché del proyecto. Devuelve {uid: ruta} de los que existen.

    No usa `objaverse.load_objects` con varios procesos: en macOS los procesos hijos
    reimportan el módulo y escriben en ~/.objaverse en lugar de en el proyecto.
    """
    import urllib.request
    from concurrent.futures import ThreadPoolExecutor

    ov = objaverse_local()
    rutas_hf = ov._load_object_paths()
    base = CACHE_OBJAVERSE / "hf-objaverse-v1"

    def uno(uid):
        if uid not in rutas_hf:
            return uid, None
        destino = base / rutas_hf[uid]
        if not destino.exists():
            destino.parent.mkdir(parents=True, exist_ok=True)
            tmp = destino.with_suffix(".tmp")
            url = f"https://huggingface.co/datasets/allenai/objaverse/resolve/main/{rutas_hf[uid]}"
            for intento in range(3):
                try:
                    urllib.request.urlretrieve(url, tmp)
                    os.replace(tmp, destino)
                    os.chmod(destino, 0o444)  # los originales son de solo lectura
                    break
                except Exception:
                    if intento == 2:
                        return uid, None
        return uid, destino

    with ThreadPoolExecutor(hilos) as ex:
        return {u: r for u, r in ex.map(uno, list(uids)) if r is not None}
