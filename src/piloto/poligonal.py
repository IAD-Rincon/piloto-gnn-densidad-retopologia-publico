"""Mallas poligonales (quads conservados): lectura, componente principal y filtros del protocolo (E-004, E-006)."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components

from . import componentes as C
from . import metricas as M
from .io_mallas import RAIZ, entorno


def importar_con_blender(lista: dict, dir_trabajo) -> dict:
    """lista: {id: {"ruta": archivo .blend/.fbx/.obj, "salida": obj poligonal}}. Devuelve conteos por id."""
    d = Path(dir_trabajo)
    d.mkdir(parents=True, exist_ok=True)
    (d / "importar_entrada.json").write_text(json.dumps({k: {a: str(b) for a, b in v.items()} for k, v in lista.items()}))
    p = subprocess.run([entorno()["blender"], "-b", "--factory-startup", "--disable-autoexec", "--python",
                        str(RAIZ / "src/blender/importar_poligonal.py"), "--", str(d / "importar_entrada.json"),
                        str(d / "importar_salida.json")], capture_output=True, text=True)
    (d / "importar_blender.log").write_text(p.stdout + p.stderr)
    f = d / "importar_salida.json"
    return json.loads(f.read_text()) if f.exists() else {}


def leer_obj_poligonal(ruta):
    """(V, caras) con caras = lista de arreglos de índices (3, 4 o más lados)."""
    vs, caras = [], []
    with open(ruta) as f:
        for linea in f:
            if linea.startswith("v "):
                vs.append(linea.split()[1:4])
            elif linea.startswith("f "):
                idx = [int(t.split("/")[0]) for t in linea.split()[1:]]
                caras.append(idx)
    V = np.asarray(vs, dtype=np.float64)
    n = len(V)
    return V, [np.asarray([i - 1 if i > 0 else n + i for i in c], dtype=np.int64) for c in caras]


def _abanico(caras):
    """Triangulación en abanico; devuelve (F, cara_de_cada_triangulo)."""
    tri, dueno = [], []
    for k, c in enumerate(caras):
        for j in range(1, len(c) - 1):
            tri.append((c[0], c[j], c[j + 1]))
            dueno.append(k)
    return np.asarray(tri, dtype=np.int64).reshape(-1, 3), np.asarray(dueno, dtype=np.int64)


def analizar(V, caras, umbral_area: float, tol_e95: float, n_muestras: int) -> dict:
    """Filtros del protocolo sobre la componente principal de una malla poligonal.

    Devuelve conteos (caras, quads, tris, n-gons de la principal), área relativa, proporción de quads,
    resultado de la reparación manifold (sobre su triangulación) y la propia componente (V, caras).
    """
    V, inv = C.fusionar_vertices(V, np.arange(len(V)).reshape(-1, 1))
    inv = inv.ravel()
    caras = [inv[c] for c in caras]
    # caras duplicadas (mismo conjunto de vértices) y degeneradas (menos de 3 vértices distintos)
    vistas, limpias, n_dup, n_deg = set(), [], 0, 0
    for c in caras:
        if len(set(c.tolist())) < 3:
            n_deg += 1
            continue
        clave = tuple(sorted(c.tolist()))
        if clave in vistas:
            n_dup += 1
            continue
        vistas.add(clave)
        limpias.append(c)
    caras = limpias
    if not caras:
        return {"error": "sin caras válidas"}
    F, dueno = _abanico(caras)
    area_cara = np.bincount(dueno, weights=M.areas_caras(V, F), minlength=len(caras))
    a = np.concatenate([c for c in caras])
    b = np.concatenate([np.roll(c, -1) for c in caras])
    _, et_v = connected_components(sp.coo_matrix((np.ones(len(a)), (a, b)), shape=(len(V), len(V))), directed=False)
    et = np.array([et_v[c[0]] for c in caras])
    ids, inv_c = np.unique(et, return_inverse=True)
    area_comp = np.bincount(inv_c, weights=area_cara)
    k = int(np.argmax(area_comp))
    principal = [c for c, e in zip(caras, inv_c) if e == k]
    lados = np.array([len(c) for c in principal])
    Fp, _ = _abanico(principal)
    usados, remap = np.unique(Fp, return_inverse=True)
    Vp, Fp = V[usados], remap.reshape(-1, 3)
    mapa = {int(u): i for i, u in enumerate(usados)}
    principal = [np.array([mapa[int(i)] for i in c]) for c in principal]
    _, _, rep = C.reparar_manifold(Vp, Fp, tol_e95, n_muestras)
    total = float(area_comp.sum())
    res = {"componentes": int(len(ids)), "area_rel_principal": float(area_comp[k] / total) if total > 0 else 0.0,
           "caras_duplicadas": n_dup, "caras_degeneradas": n_deg,
           "caras_principal": int(len(lados)), "quads_principal": int((lados == 4).sum()),
           "tris_principal": int((lados == 3).sum()), "ngons_principal": int((lados > 4).sum()),
           "prop_quads_principal": float((lados == 4).mean()), "tri_equiv_principal": int(len(Fp)),
           "rep_total": rep["reparaciones_total"], "e95_reparacion": rep["e95_reparacion"],
           "manifold_tras_reparar": rep["manifold"], "reparacion_aceptada": rep["aceptada"],
           "aristas_borde": rep["aristas_borde"]}
    res["_V"], res["_caras"] = Vp, principal
    return res


def motivo_rechazo(r: dict, f: dict) -> str:
    """Primer filtro que falla, en el orden del protocolo ('' si pasa todos)."""
    if r.get("error"):
        return "error: " + str(r["error"])
    if r["area_rel_principal"] < f["umbral_area_principal"]:
        return "área de la componente principal"
    if not r["reparacion_aceptada"]:
        return "no manifold ni reparable sin cambiar la forma"
    if r["prop_quads_principal"] <= f["proporcion_quads_min"]:
        return "proporción de quads"
    if not (f["caras_min"] <= r["caras_principal"] <= f["caras_max"]):
        return "número de caras"
    return ""
