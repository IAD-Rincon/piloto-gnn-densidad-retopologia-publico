import numpy as np
import pytest

from piloto import metricas as M
from piloto.io_mallas import RAIZ, cargar_obj, entorno, guardar_obj
from piloto.mallas_prueba import esfera
from piloto.remallado import ErrorRemallado, remallar

pytestmark = pytest.mark.skipif(not (RAIZ / entorno()["remesh_sizing"]).exists(),
                                reason="remesh_sizing no compilado")


def _long_aristas(V, F):
    e = np.unique(np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1), axis=0)
    return np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1), 0.5 * (V[e[:, 0]] + V[e[:, 1]])


def test_obj_ida_y_vuelta(tmp_path):
    V, F = esfera(2)
    guardar_obj(tmp_path / "a.obj", V, F)
    V2, F2 = cargar_obj(tmp_path / "a.obj")
    assert np.array_equal(V, V2) and np.array_equal(F, F2)


def test_tamano_uniforme():
    V, F = esfera(5)
    h = 0.15
    V2, F2, info = remallar(V, F, np.full(len(V), h), 5)
    L, _ = _long_aristas(V2, F2)
    assert 0.8 * h < np.median(L) < 4 / 3 * h
    assert M.validez_topologica(V2, F2)["valida"]
    assert M.e95(V, F, V2, F2, M.diagonal_caja(V), 20_000, 0) < 0.01


def test_tamano_en_gradiente_sigue_al_campo():
    V, F = esfera(5)
    t = (V[:, 2] + 1) / 2
    h = 0.05 + 0.20 * t  # fino abajo, grueso arriba
    V2, F2, _ = remallar(V, F, h, 5)
    L, mid = _long_aristas(V2, F2)
    abajo, arriba = np.median(L[mid[:, 2] < -0.6]), np.median(L[mid[:, 2] > 0.6])
    assert arriba > 2.0 * abajo


def test_tamanos_invalidos_fallan():
    V, F = esfera(2)
    h = np.full(len(V), 0.3)
    h[0] = -1
    with pytest.raises(ErrorRemallado) as e:
        remallar(V, F, h, 1)
    assert e.value.codigo == 5
