import numpy as np
import pytest

from piloto import componentes as C
from piloto.mallas_prueba import esfera

TOL, N = 1e-4, 20_000


def test_fusionar_vertices_une_costuras():
    V, F = esfera(2)
    Vd = V[F].reshape(-1, 3)                     # sopa de triángulos: 3 vértices por cara
    Fd = np.arange(len(Vd)).reshape(-1, 3)
    V2, F2 = C.fusionar_vertices(Vd, Fd)
    assert len(V2) == len(V) and len(F2) == len(F)
    assert C.medidas_topologicas(V2, F2)["manifold"]


def test_componente_principal_por_area():
    V, F = esfera(3)
    r = 1 / np.sqrt(3)                           # área 1/3 de la grande → fracción 0.75
    V2, F2 = np.vstack([V * r + 10, V]), np.vstack([F, F + len(V)])
    Vp, Fp, info = C.componente_principal(V2, F2)
    assert info["componentes"] == 2 and info["componentes_descartadas"] == 1
    assert info["area_rel_principal"] == pytest.approx(0.75, abs=1e-9)
    assert len(Fp) == len(F) and np.abs(Vp).max() <= 1.0 + 1e-12
    assert info["caras_descartadas"] == len(F)


def test_malla_limpia_no_se_repara():
    V, F = esfera(3)
    V2, F2, info = C.reparar_manifold(V, F, TOL, N)
    assert info["reparaciones_total"] == 0 and info["aceptada"] and info["e95_reparacion"] == 0.0
    assert np.array_equal(F, F2)


def test_repara_duplicadas_y_degeneradas_sin_cambiar_forma():
    V, F = esfera(3)
    F2 = np.vstack([F, F[:5][:, ::-1], [[0, 0, 1]]])   # 5 duplicadas invertidas + 1 degenerada
    V3, F3, info = C.reparar_manifold(V, F2, TOL, N)
    assert info["caras_duplicadas"] == 5 and info["caras_degeneradas"] == 1
    assert info["manifold"] and info["aceptada"] and len(F3) == len(F)
    assert info["e95_reparacion"] <= TOL


def test_repara_arista_no_manifold():
    V, F = esfera(3)
    V2 = np.vstack([V, [V[F[0, 0]] * 1.02]])            # aleta diminuta sobre una arista
    F2 = np.vstack([F, [[F[0, 0], F[0, 1], len(V)]]])
    assert not C.medidas_topologicas(V2, F2)["manifold"]
    _, _, info = C.reparar_manifold(V2, F2, 1e-2, N)
    assert info["caras_por_arista_no_manifold"] >= 1 and info["manifold"]


def test_rechaza_si_la_reparacion_cambia_la_forma():
    V, F = esfera(2)
    # dos esferas unidas por un solo vértice: al separar el vértice se pierde una de ellas
    V2 = np.vstack([V, V + [2.0, 0, 0]])
    F2 = np.vstack([F, F + len(V)])
    a = int(np.argmax(V[:, 0])); b = len(V) + int(np.argmin(V[:, 0]))
    F2[F2 == b] = a
    _, _, info = C.reparar_manifold(V2, F2, TOL, N)
    assert info["vertices_no_manifold_separados"] == 1 and info["fragmentos_descartados"] == 1
    assert not info["aceptada"] and info["motivo_rechazo"] == "la reparación cambia la forma"
