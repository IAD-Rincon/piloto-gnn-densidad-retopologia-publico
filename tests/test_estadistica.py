import pytest

from piloto import estadistica as E


def test_auc():
    assert E.auc([3, 4, 5], [0, 1, 2]) == 1.0
    assert E.auc([0, 1], [2, 3]) == 0.0
    assert E.auc([1, 2], [1, 2]) == 0.5
    assert E.auc([0.9, 0.6, 0.4], [0.5, 0.2]) == pytest.approx(5 / 6)


def test_youden_y_sens_espec():
    pos, neg = [0.9, 0.8, 0.7, 0.4], [0.5, 0.3, 0.2, 0.1]
    y = E.umbral_youden(pos, neg)
    assert 0.5 < y["umbral"] < 0.7
    assert y["sensibilidad"] == 0.75 and y["especificidad"] == 1.0 and y["j"] == pytest.approx(0.75)
    assert E.sens_espec(pos, neg, 0.45) == (0.75, 0.75)


def test_wilson():
    lo, hi = E.wilson(2, 50)
    assert lo == pytest.approx(0.0110, abs=1e-3) and hi == pytest.approx(0.1346, abs=1e-3)
    lo, hi = E.wilson(0, 10)
    assert lo == 0.0 and hi == pytest.approx(0.2775, abs=1e-3)


def test_bootstrap_agrupado_separacion_perfecta():
    P = {f"m{i}": 0.9 + 0.001 * i for i in range(10)}
    N2 = {k: 0.1 for k in P}
    N1 = {f"s{i}": 0.2 for i in range(10)}
    ic = E.bootstrap_agrupado(P, N1, N2, 0.5, 200, 0)
    assert ic["auc"] == [1.0, 1.0] and ic["especificidad"] == [1.0, 1.0]
