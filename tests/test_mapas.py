import numpy as np
import pytest

from piloto import etiquetas as E
from piloto import mapas as Mp
from piloto import verificacion as Vf
from piloto.mallas_prueba import esfera, toro


@pytest.fixture(scope="module")
def malla():
    V, F = esfera(4)
    L, a = Mp.operadores(V, F)
    return V, F, L, a


def test_normalizar_integra_al_presupuesto(malla):
    V, F, L, a = malla
    rho = Mp.normalizar(1 + V[:, 2] ** 2, a, 5000)
    assert np.sum(rho * a) == pytest.approx(5000)
    assert np.sum(Mp.mapa_uni(a) * a) == pytest.approx(1.0) and np.ptp(Mp.mapa_uni(a)) < 1e-12


def test_suavizar_conserva_integral_y_reduce_variacion(malla):
    V, F, L, a = malla
    u = (V[:, 2] > 0).astype(float)
    s = Mp.suavizar(u, L, a, 0.1)
    assert np.sum(s * a) == pytest.approx(np.sum(u * a), rel=1e-9)
    assert s.max() <= 1 + 1e-9 and s.min() >= -1e-9 and np.var(s) < np.var(u)
    assert np.allclose(Mp.suavizar(u, L, a, 0.0), u)
    assert np.allclose(Mp.suavizar(np.ones(len(a)), L, a, 0.3), 1.0)


def test_curvatura_de_esfera_y_curv_en_toro(malla):
    V, F, L, a = malla
    assert np.median(Mp.curvatura_media_abs(V, L, a)) == pytest.approx(1.0, rel=0.03)      # esfera unitaria: H = 1
    Vt, Ft = toro(1.0, 0.3, 120, 48)
    Lt, at = Mp.operadores(Vt, Ft)
    rho, _ = Mp.mapa_curv(Vt, Lt, at, 0.1, 0.02)
    r = np.linalg.norm(Vt[:, :2], axis=1)
    # toro: H = (R + 2r·cos v) / (2r(R + r·cos v)) → ≈ 2.05 en el ecuador exterior y ≈ 0.95 en el interior
    assert rho[r > 1.25].mean() > 1.5 * rho[r < 0.75].mean()
    assert np.sum(rho * at) == pytest.approx(1.0)


def test_escala_desde_densidad(malla):
    V, F, L, a = malla
    assert np.allclose(Mp.escala_desde_densidad(np.full(len(a), 7.0), a, 0.25, 4), 1.0)
    rho = np.where(V[:, 2] > 0, 4.0, 1.0)
    s = Mp.escala_desde_densidad(rho, a, 0.25, 4)
    assert s[V[:, 2] < 0].mean() / s[V[:, 2] > 0].mean() == pytest.approx(2.0)             # densidad x4 → arista /2
    assert np.sum(a / s**2) == pytest.approx(a.sum(), rel=1e-6)                            # el total de caras no cambia
    assert Mp.escala_desde_densidad(np.where(V[:, 2] > 0.9, 1e6, 1.0), a, 0.25, 4).min() == 0.25


def _rejilla_dos_densidades():
    """Plano [0,2]x[0,1]: mitad izquierda con quads de lado 0.1, derecha de 0.05 (unidas por una fila de transición)."""
    def bloque(x0, n, off):
        xs, ys = np.linspace(x0, x0 + 1, n + 1), np.linspace(0, 1, n + 1)
        V = np.array([[x, y, 0.0] for y in ys for x in xs])
        c = [np.array([j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i]) + off
             for j in range(n) for i in range(n)]
        return V, c
    V1, c1 = bloque(0.0, 10, 0)
    V2, c2 = bloque(1.0, 20, len(V1))
    return np.vstack([V1, V2]), c1 + c2


def test_oraculo_recupera_la_razon_de_densidades():
    Va, caras = _rejilla_dos_densidades()
    dens, _, _ = E.densidad_artista(Va, caras)
    assert dens[:100].mean() == pytest.approx(100.0) and dens[100:].mean() == pytest.approx(400.0)
    # malla del grafo: triangulación fina del mismo plano
    xs, ys = np.linspace(0, 2, 81), np.linspace(0, 1, 41)
    Vg = np.array([[x, y, 0.0] for y in ys for x in xs])
    Fg = np.array([[j * 81 + i, j * 81 + i + 1, (j + 1) * 81 + i + 1] for j in range(40) for i in range(80)] +
                  [[j * 81 + i, (j + 1) * 81 + i + 1, (j + 1) * 81 + i] for j in range(40) for i in range(80)])
    L, a = Mp.operadores(Vg, Fg)
    rho, cruda = E.oraculo(Vg, L, a, Va, caras, 0.02)
    assert np.sum(rho * a) == pytest.approx(1.0)
    izq, der = rho[Vg[:, 0] < 0.8].mean(), rho[Vg[:, 0] > 1.2].mean()
    assert der / izq == pytest.approx(4.0, rel=0.05)
    assert np.sum(rho * a * 500) == pytest.approx(500)                                     # presupuesto = integral


def test_verificador(malla):
    V, F, L, a = malla
    ar = Vf.aristas_unicas(F)
    um = {"log_min": -2.0, "log_max": 2.0, "salto_max": 0.5}
    buena = 1 + 0.3 * V[:, 2]
    ok, motivo, r = Vf.verificar(buena, a, ar, um)
    assert ok and motivo == "" and np.sum(r * a) == pytest.approx(1.0)
    mala = buena.copy(); mala[3] = np.nan
    assert Vf.verificar(mala, a, ar, um)[:2] == (False, "valores no finitos")
    mala = buena.copy(); mala[3] = -1
    assert Vf.verificar(mala, a, ar, um)[:2] == (False, "valores no positivos")
    assert Vf.verificar(np.exp(5 * V[:, 2]), a, ar, um)[1] in ("por debajo del límite mínimo", "por encima del límite máximo")
    pico = buena.copy(); pico[10] *= 4
    assert Vf.verificar(pico, a, ar, um)[1] == "salto entre vecinos"
    curv = np.ones(len(a))
    r, info = Vf.con_respaldo(pico, curv, a, ar, um)
    assert info == {"aceptado": False, "motivo": "salto entre vecinos", "respaldo": True} and np.ptp(r) < 1e-12
    r, info = Vf.con_respaldo(buena, curv, a, ar, um)
    assert info["aceptado"] and not info["respaldo"]
