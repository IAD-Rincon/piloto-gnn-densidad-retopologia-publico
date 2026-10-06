import numpy as np
import pytest

from piloto import metricas as M
from piloto.mallas_prueba import esfera, toro

N = 50_000


def test_muestreo_reproducible_y_uniforme_por_area():
    V = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [3, 0, 5], [6, 0, 5], [3, 2, 5]], float)  # áreas 0.5 y 3
    F = np.array([[0, 1, 2], [3, 4, 5]])
    a = M.muestrear_superficie(V, F, N, 1)
    assert np.array_equal(a, M.muestrear_superficie(V, F, N, 1))
    assert not np.array_equal(a, M.muestrear_superficie(V, F, N, 2))
    frac = (a[:, 2] > 2.5).mean()
    assert abs(frac - 3 / 3.5) < 0.01


def test_distancia_punto_plano():
    V = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], float)
    F = np.array([[0, 1, 2]])
    P = np.array([[0.2, 0.2, 0.7], [0.2, 0.2, -0.3]])
    assert np.allclose(M.distancia_punto_superficie(P, V, F), [0.7, 0.3])


def test_e95_mallas_identicas_es_cero():
    V, F = esfera(3)
    r = M.fidelidad(V, F, V, F, M.diagonal_caja(V), N, 0)
    assert r["e95"] < 1e-9 and r["chamfer"] < 1e-9


@pytest.mark.parametrize("dr", [0.01, 0.05])
def test_esferas_concentricas(dr):
    V, F = esfera(5)
    diag = M.diagonal_caja(V)
    r = M.fidelidad(V, F, V * (1 + dr), F, diag, N, 0)
    assert r["e95"] == pytest.approx(dr / diag, rel=0.02)
    assert r["chamfer"] == pytest.approx(dr / diag, rel=0.02)


def test_e95_toma_la_peor_direccion():
    V, F = esfera(4)
    cent = V[F].mean(axis=1)
    Fh = F[cent[:, 2] > 0]  # hemisferio: cerca de la esfera, pero la esfera queda lejos de él
    r = M.fidelidad(V, Fh, V, F, M.diagonal_caja(V), N, 0)
    assert r["p95_ab"] < 1e-9
    assert r["p95_ba"] > 0.2
    assert r["e95"] == r["p95_ba"]


def test_normaliza_por_la_diagonal_dada():
    V, F = esfera(3)
    a = M.e95(V, F, V * 1.1, F, 1.0, N, 0)
    b = M.e95(V, F, V * 1.1, F, 4.0, N, 0)
    assert a == pytest.approx(4 * b)


def test_error_presupuesto():
    assert M.error_presupuesto(5250, 5000) == pytest.approx(0.05)
    assert M.error_presupuesto(1800, 2000) == pytest.approx(-0.10)


def test_validez_esfera_y_toro():
    for V, F in (esfera(3), toro(secciones_mayor=40, secciones_menor=16)):
        r = M.validez_topologica(V, F)
        assert r["valida"] and r["aristas_borde"] == 0 and r["componentes"] == 1


def test_validez_detecta_defectos():
    V, F = esfera(2)
    # arista no manifold: una tercera cara sobre una arista existente
    V2 = np.vstack([V, [[0, 0, 3.0]]])
    F2 = np.vstack([F, [[F[0, 0], F[0, 1], len(V)]]])
    assert M.validez_topologica(V2, F2, autointersecciones=False)["aristas_no_manifold"] == 1
    # cara degenerada
    F3 = np.vstack([F, [[0, 0, 1]]])
    assert M.validez_topologica(V, F3, autointersecciones=False)["caras_degeneradas"] >= 1
    # dos componentes
    V4, F4 = np.vstack([V, V + 5]), np.vstack([F, F + len(V)])
    r = M.validez_topologica(V4, F4)
    assert r["componentes"] == 2 and not r["valida"] and r["autointersecciones"] == 0
    # autointersección: dos esferas solapadas
    V5 = np.vstack([V, V + [0.5, 0, 0]])
    r = M.validez_topologica(V5, F4)
    assert r["autointersecciones"] > 0 and not r["valida"]
    # borde
    assert M.validez_topologica(V, F[1:], autointersecciones=False)["aristas_borde"] == 3


def test_forma_caras():
    eq = np.array([[0, 0, 0], [1, 0, 0], [0.5, np.sqrt(3) / 2, 0]])
    r = M.forma_caras(eq, np.array([[0, 1, 2]]))
    assert r["aspecto_q50"] == pytest.approx(1.0) and r["ang_min_q50"] == pytest.approx(60.0)
    rect = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], float)
    r = M.forma_caras(rect, np.array([[0, 1, 2]]))
    assert r["ang_min_q50"] == pytest.approx(45.0)
    assert r["aspecto_q50"] == pytest.approx((np.sqrt(2) / 2) / (2 * (1 - np.sqrt(2) / 2)))
