import numpy as np
import pytest

from piloto.tamano import calibrar_presupuesto


def _falso(factor, fallar_en=None):
    llamadas = []

    def remallar(V, F, pedido, escala, limite_s):
        llamadas.append(pedido)
        if fallar_en and len(llamadas) == fallar_en:
            raise RuntimeError("fallo simulado")
        return np.zeros((1, 3)), [np.arange(4)] * int(round(pedido * factor)), {"segundos": 1.0}
    return remallar, llamadas


def test_converge_dentro_de_tolerancia():
    rem, llamadas = _falso(1.4)                       # el remallador devuelve 40 % más caras de las pedidas
    _, caras, info = calibrar_presupuesto(None, None, None, 5000, 0.05, 6, 10, remallar=rem)
    assert info["dentro_tolerancia"] and abs(len(caras) - 5000) <= 250
    assert info["iteraciones"] == 2 and llamadas[0] == 5000 and info["segundos_total"] == 2.0


def test_acierta_a_la_primera_y_respeta_max_iter():
    rem, _ = _falso(1.02)
    assert calibrar_presupuesto(None, None, None, 2000, 0.05, 6, 10, remallar=rem)[2]["iteraciones"] == 1

    def terco(V, F, pedido, escala, limite_s):        # siempre devuelve lo mismo
        return np.zeros((1, 3)), [np.arange(4)] * 9000, {"segundos": 1.0}
    info = calibrar_presupuesto(None, None, None, 5000, 0.05, 4, 10, remallar=terco)[2]
    assert info["iteraciones"] == 4 and not info["dentro_tolerancia"] and info["error_presupuesto"] == pytest.approx(0.8)


def test_fallos():
    rem, _ = _falso(1.4, fallar_en=1)
    with pytest.raises(RuntimeError):
        calibrar_presupuesto(None, None, None, 5000, 0.05, 6, 10, remallar=rem)
    rem, _ = _falso(1.4, fallar_en=2)                 # falla el segundo intento: se conserva el primero
    _, caras, info = calibrar_presupuesto(None, None, None, 5000, 0.05, 6, 10, remallar=rem)
    assert len(caras) == 7000 and info["fallo_tras_mejor"] == "fallo simulado" and not info["dentro_tolerancia"]
