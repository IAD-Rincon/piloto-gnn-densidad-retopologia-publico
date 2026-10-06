"""Envoltorio de `remesh_sizing` (CGAL) vía subprocess."""
from __future__ import annotations

import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np

from .io_mallas import RAIZ, cargar_obj, entorno, guardar_obj


class ErrorRemallado(RuntimeError):
    def __init__(self, codigo: int, stderr: str):
        super().__init__(f"remesh_sizing terminó con código {codigo}: {stderr.strip()}")
        self.codigo = codigo
        self.stderr = stderr


def version_remesh_sizing() -> str:
    exe = RAIZ / entorno()["remesh_sizing"]
    return subprocess.run([str(exe), "--version"], capture_output=True, text=True, check=True).stdout.strip()


def remallar(V: np.ndarray, F: np.ndarray, h: np.ndarray, n_iter: int, dir_salida=None, nombre="remallado"):
    """Remalla (V, F) con longitud de arista objetivo `h` por vértice.

    Devuelve (V2, F2, info). Si `dir_salida` es None se usa un directorio temporal
    que se borra; si no, se conservan entrada, tamaños y salida.
    """
    h = np.asarray(h, dtype=np.float64).ravel()
    if len(h) != len(V):
        raise ValueError("h debe tener un valor por vértice")
    exe = RAIZ / entorno()["remesh_sizing"]
    tmp = None
    if dir_salida is None:
        tmp = tempfile.TemporaryDirectory()
        dir_salida = tmp.name
    d = Path(dir_salida)
    d.mkdir(parents=True, exist_ok=True)
    entrada, tam, salida = d / f"{nombre}_entrada.obj", d / f"{nombre}_tamanos.txt", d / f"{nombre}.obj"
    try:
        guardar_obj(entrada, V, F)
        np.savetxt(tam, h, fmt="%.17g")
        t0 = time.perf_counter()
        p = subprocess.run([str(exe), str(entrada), str(salida), str(tam), str(int(n_iter))],
                           capture_output=True, text=True)
        segundos = time.perf_counter() - t0
        if p.returncode != 0:
            raise ErrorRemallado(p.returncode, p.stderr)
        V2, F2 = cargar_obj(salida)
        info = {"segundos": segundos, "stdout": p.stdout.strip(), "n_iter": int(n_iter),
                "caras": int(len(F2)), "vertices": int(len(V2))}
        return V2, F2, info
    finally:
        if tmp is not None:
            tmp.cleanup()
