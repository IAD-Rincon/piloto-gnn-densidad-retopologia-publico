"""Calibración del presupuesto: ajusta el número de caras pedido a QuadriFlow hasta quedar dentro de la tolerancia."""
from __future__ import annotations

import numpy as np

from .remallado_quads import remallar_quads_quadriflow


def calibrar_presupuesto(V, F, escala, presupuesto: int, tolerancia: float, max_iter: int, limite_s: float,
                         remallar=remallar_quads_quadriflow):
    """Iteración de punto fijo sobre la escala global: pedido ← pedido · presupuesto / caras obtenidas.

    Devuelve (X, caras, info) del intento con menor error. info: iteraciones, pedido_final, error_presupuesto,
    dentro_tolerancia, segundos_total, historial [(pedido, obtenidas)].
    Lanza RuntimeError si ningún intento produce malla.
    """
    pedido, mejor, hist, seg, ultimo_error = float(presupuesto), None, [], 0.0, None
    for it in range(1, max_iter + 1):
        try:
            X, caras, info = remallar(V, F, int(round(pedido)), escala, limite_s=limite_s)
        except RuntimeError as e:
            ultimo_error = str(e)
            break
        seg += info["segundos"]
        n = len(caras)
        hist.append((int(round(pedido)), n))
        err = (n - presupuesto) / presupuesto
        if mejor is None or abs(err) < abs(mejor[2]):
            mejor = (X, caras, err, int(round(pedido)))
        if abs(err) <= tolerancia or n == 0:
            break
        pedido = float(np.clip(pedido * presupuesto / n, 0.1 * presupuesto, 10 * presupuesto))
    if mejor is None:
        raise RuntimeError(ultimo_error or "sin resultado")
    X, caras, err, ped = mejor
    return X, caras, {"iteraciones": len(hist), "pedido_final": ped, "error_presupuesto": float(err),
                      "dentro_tolerancia": bool(abs(err) <= tolerancia), "segundos_total": seg, "historial": hist,
                      "fallo_tras_mejor": ultimo_error}


def calibrar_presupuesto_v2(V, F, escala, presupuesto: int, tolerancia: float, max_iter: int, limite_s: float,
                            remallar=remallar_quads_quadriflow):
    """Como `calibrar_presupuesto`, pero el siguiente pedido se elige en escala log-log con el historial:

    - si ya hay un intento por debajo y otro por encima del presupuesto, interpola entre los dos más cercanos
      (y si el pedido interpolado repite uno ya probado, toma la media geométrica del intervalo);
    - si no, secante con los dos últimos intentos (pendiente acotada a [0.3, 3]);
    - con un solo intento, punto fijo (pedido · presupuesto / obtenidas).
    Un intento fallido no corta la calibración si ya hay alguno bueno: se prueba un pedido 3 % mayor.
    """
    pedido, mejor, hist, seg, errores = float(presupuesto), None, [], 0.0, []
    lb = np.log(presupuesto)
    for _ in range(max_iter):
        p_int = int(round(pedido))
        try:
            X, caras, info = remallar(V, F, p_int, escala, limite_s=limite_s)
        except RuntimeError as e:
            errores.append(f"{p_int}: {str(e)[:80]}")
            pedido *= 1.03
            continue
        seg += info["segundos"]
        n = len(caras)
        hist.append((p_int, n))
        if n == 0:
            break
        err = (n - presupuesto) / presupuesto
        if mejor is None or abs(err) < abs(mejor[2]):
            mejor = (X, caras, err, p_int)
        if abs(err) <= tolerancia:
            break
        pts = sorted({p: m for p, m in hist if m > 0}.items())
        bajo = [(p, m) for p, m in pts if m < presupuesto]
        alto = [(p, m) for p, m in pts if m > presupuesto]
        if bajo and alto:
            (p0, n0), (p1, n1) = max(bajo, key=lambda t: t[1]), min(alto, key=lambda t: t[1])
            t = (lb - np.log(n0)) / (np.log(n1) - np.log(n0))
            nuevo = float(np.exp(np.log(p0) + t * (np.log(p1) - np.log(p0))))
            if any(abs(int(round(nuevo)) - p) <= max(1, 0.002 * p) for p, _ in pts):
                nuevo = float(np.sqrt(p0 * p1))
        elif len(pts) >= 2 and pts[-1][1] != pts[-2][1]:
            (p0, n0), (p1, n1) = hist[-2], hist[-1]
            if p0 != p1 and n0 != n1:
                m = float(np.clip((np.log(n1) - np.log(n0)) / (np.log(p1) - np.log(p0)), 0.3, 3.0))
            else:
                m = 1.0
            nuevo = float(np.exp(np.log(p1) + (lb - np.log(n1)) / m))
        else:
            nuevo = pedido * presupuesto / n
        pedido = float(np.clip(nuevo, 0.1 * presupuesto, 10 * presupuesto))
        # la respuesta de QuadriFlow al pedido es ruidosa y determinista: repetir un pedido no aporta nada,
        # así que se toma el entero no probado más cercano (equivale a un intento nuevo junto al objetivo)
        probados, base, k = {p for p, _ in hist}, int(round(pedido)), 0
        while base + k in probados:
            k = -k if k > 0 else -k + 1
        pedido = float(base + k)
    if mejor is None:
        raise RuntimeError("; ".join(errores) or "sin resultado")
    X, caras, err, ped = mejor
    return X, caras, {"iteraciones": len(hist) + len(errores), "pedido_final": ped, "error_presupuesto": float(err),
                      "dentro_tolerancia": bool(abs(err) <= tolerancia), "segundos_total": seg, "historial": hist,
                      "intentos_fallidos": errores}
