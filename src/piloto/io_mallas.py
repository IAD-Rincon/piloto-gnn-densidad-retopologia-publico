"""Lectura/escritura de mallas triangulares, hashes y rutas del proyecto."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import yaml

RAIZ = Path(__file__).resolve().parents[2]


def cargar_yaml(ruta) -> dict:
    with open(RAIZ / ruta) as f:
        return yaml.safe_load(f)


def entorno() -> dict:
    return cargar_yaml("config/entorno.yaml")


def sha256(ruta) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def rel(ruta) -> str:
    """Ruta relativa a la raíz del proyecto (para CSV y reportes)."""
    return str(Path(ruta).resolve().relative_to(RAIZ))


def guardar_obj(ruta, V: np.ndarray, F: np.ndarray) -> None:
    """OBJ ASCII con 17 dígitos; conserva el orden de vértices."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w") as f:
        np.savetxt(f, V, fmt="v %.17g %.17g %.17g")
        np.savetxt(f, np.asarray(F) + 1, fmt="f %d %d %d")


def cargar_obj(ruta):
    """Lector mínimo de OBJ triangular (solo líneas v y f)."""
    vs, fs = [], []
    with open(ruta) as f:
        for linea in f:
            if linea.startswith("v "):
                vs.append(linea.split()[1:4])
            elif linea.startswith("f "):
                fs.append([t.split("/")[0] for t in linea.split()[1:4]])
    return np.asarray(vs, dtype=np.float64), np.asarray(fs, dtype=np.int64) - 1


def guardar_ply(ruta, V: np.ndarray, F: np.ndarray) -> None:
    """PLY binario little-endian con vértices float64."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    V = np.asarray(V, dtype="<f8")
    F = np.asarray(F, dtype="<i4")
    cab = (
        "ply\nformat binary_little_endian 1.0\n"
        f"element vertex {len(V)}\nproperty double x\nproperty double y\nproperty double z\n"
        f"element face {len(F)}\nproperty list uchar int vertex_indices\nend_header\n"
    )
    caras = np.empty(len(F), dtype=[("n", "u1"), ("i", "<i4", (3,))])
    caras["n"] = 3
    caras["i"] = F
    with open(ruta, "wb") as f:
        f.write(cab.encode("ascii"))
        f.write(V.tobytes())
        f.write(caras.tobytes())


def cargar_malla(ruta):
    """(V, F) triangulares, sin fusionar ni reordenar vértices."""
    ruta = Path(ruta)
    if ruta.suffix.lower() == ".obj":
        return cargar_obj(ruta)
    import trimesh

    m = trimesh.load(ruta, process=False, force="mesh")
    return np.asarray(m.vertices, dtype=np.float64), np.asarray(m.faces, dtype=np.int64)
