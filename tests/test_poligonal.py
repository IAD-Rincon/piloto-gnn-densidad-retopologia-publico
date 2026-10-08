import numpy as np

from piloto import poligonal as P


def _rejilla(n, z=0.0, dx=0.0):
    xs = np.linspace(0, 1, n + 1)
    V = np.array([[x + dx, y, z] for y in xs for x in xs])
    caras = [np.array([j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i])
             for j in range(n) for i in range(n)]
    return V, caras


def test_leer_obj_poligonal(tmp_path):
    (tmp_path / "a.obj").write_text("v 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nv 2 0 0\nf 1 2 3 4\nf 2/1 5/2 3/3\nf -5 -4 -3\n")
    V, caras = P.leer_obj_poligonal(tmp_path / "a.obj")
    assert len(V) == 5 and [len(c) for c in caras] == [4, 3, 3] and caras[2].tolist() == [0, 1, 2]


def test_analizar_componente_principal_y_quads():
    V1, c1 = _rejilla(6)                      # 36 quads, área 1
    V2, c2 = _rejilla(2, z=5.0)               # 4 quads; se trianguliza → 8 tris, área 1/3 tras escalar
    V2 = V2 * [1 / np.sqrt(3), 1 / np.sqrt(3), 1]
    tris = [t for c in c2 for t in (c[[0, 1, 2]], c[[0, 2, 3]])]
    V = np.vstack([V1, V2])
    caras = c1 + [t + len(V1) for t in tris] + [c1[0].copy()]     # + una cara duplicada
    r = P.analizar(V, caras, 0.75, 1e-4, 5000)
    assert r["componentes"] == 2 and abs(r["area_rel_principal"] - 0.75) < 1e-9
    assert r["caras_principal"] == 36 and r["quads_principal"] == 36 and r["prop_quads_principal"] == 1.0
    assert r["caras_duplicadas"] == 1 and r["tri_equiv_principal"] == 72 and r["reparacion_aceptada"]
    f = {"umbral_area_principal": 0.75, "proporcion_quads_min": 0.8, "caras_min": 10, "caras_max": 100}
    assert P.motivo_rechazo(r, f) == ""
    assert P.motivo_rechazo(r, {**f, "caras_min": 1000}) == "número de caras"
    assert P.motivo_rechazo(r, {**f, "umbral_area_principal": 0.9}) == "área de la componente principal"
