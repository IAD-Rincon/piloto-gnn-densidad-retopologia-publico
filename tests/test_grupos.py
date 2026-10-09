import numpy as np

from piloto import grupos as G
from piloto.mallas_prueba import esfera, toro


def test_d2_invariante_a_rotacion_y_distingue_formas():
    V, F = esfera(3)
    V = V / (2 * np.sqrt(3))                                   # diagonal 1
    R = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])
    a, b = G.descriptor_d2(V, F, 200_000, 32, 0), G.descriptor_d2(V @ R.T, F, 200_000, 32, 5)
    Vt, Ft = toro(secciones_mayor=60, secciones_menor=24)
    Vt = Vt / np.linalg.norm(Vt.max(0) - Vt.min(0))
    c = G.descriptor_d2(Vt, Ft, 200_000, 32, 0)
    assert np.abs(a - b).sum() < 0.03 < np.abs(a - c).sum()


def test_agrupar_y_particion_sin_fuga():
    ids = [f"m{i}" for i in range(200)]
    claves = {i: {f"archivo:{k // 2}", f"autor:{k % 37}" if k < 60 else f"autor:u{k}"} for k, i in enumerate(ids)}
    g = G.agrupar(ids, claves, [("m150", "m199")])
    assert g["m0"] == g["m1"] and g["m150"] == g["m199"] and g["m0"] == g["m37"]
    part = G.particionar(g, {"train": 0.7, "val": 0.15, "test_proxy": 0.15}, 0)
    por_grupo = {}
    for i in ids:
        por_grupo.setdefault(g[i], set()).add(part[i])
    assert all(len(s) == 1 for s in por_grupo.values())        # ningún grupo en dos particiones
    n = {p: sum(1 for i in ids if part[i] == p) for p in ("train", "val", "test_proxy")}
    assert sum(n.values()) == 200 and all(v > 0 for v in n.values())
    assert part == G.particionar(g, {"train": 0.7, "val": 0.15, "test_proxy": 0.15}, 0)
