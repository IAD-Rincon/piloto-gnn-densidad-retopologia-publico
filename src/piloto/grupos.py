"""Grupos de identidad (procedencia, autor, casi-duplicados) y particiones por grupo."""
from __future__ import annotations

import numpy as np

from . import metricas as M


def descriptor_d2(V, F, n_pares: int, bins: int, semilla: int) -> np.ndarray:
    """Histograma D2 (distancias entre pares de puntos de la superficie), normalizado a suma 1.

    La malla debe venir normalizada (diagonal 1): el rango del histograma es [0, 1]. Invariante a rotación.
    """
    a = M.muestrear_superficie(V, F, n_pares, semilla)
    b = M.muestrear_superficie(V, F, n_pares, semilla + 1)
    h, _ = np.histogram(np.linalg.norm(a - b, axis=1), bins=bins, range=(0.0, 1.0))
    return h / h.sum()


class UnionFind:
    def __init__(self, claves):
        self.p = {k: k for k in claves}

    def raiz(self, k):
        while self.p[k] != k:
            self.p[k] = self.p[self.p[k]]
            k = self.p[k]
        return k

    def unir(self, a, b):
        ra, rb = self.raiz(a), self.raiz(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)


def agrupar(ids, claves_por_id: dict, pares_duplicados) -> dict:
    """Une piezas que comparten cualquier clave (archivo de origen, autor...) o que son casi-duplicadas."""
    uf = UnionFind(ids)
    primero = {}
    for i in ids:
        for clave in claves_por_id[i]:
            if clave in primero:
                uf.unir(i, primero[clave])
            else:
                primero[clave] = i
    for a, b in pares_duplicados:
        uf.unir(a, b)
    return {i: uf.raiz(i) for i in ids}


def particionar(grupo_por_id: dict, fracciones: dict, semilla: int) -> dict:
    """Asigna GRUPOS completos a particiones. Recorre los grupos de mayor a menor (empates en orden aleatorio
    con semilla) y coloca cada uno en la partición con mayor déficit relativo de piezas."""
    rng = np.random.default_rng(semilla)
    tam = {}
    for g in grupo_por_id.values():
        tam[g] = tam.get(g, 0) + 1
    grupos = sorted(tam)
    rng.shuffle(grupos)
    grupos.sort(key=lambda g: -tam[g])
    total = len(grupo_por_id)
    cuenta = dict.fromkeys(fracciones, 0)
    asign = {}
    for g in grupos:
        p = max(fracciones, key=lambda k: (fracciones[k] * total - cuenta[k]) / (fracciones[k] * total))
        asign[g] = p
        cuenta[p] += tam[g]
    return {i: asign[g] for i, g in grupo_por_id.items()}
