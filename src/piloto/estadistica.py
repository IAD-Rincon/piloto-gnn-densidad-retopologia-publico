"""Estadística de apoyo: AUC, Youden, bootstrap agrupado, Wilson."""
from __future__ import annotations

import numpy as np
from scipy import stats


def auc(pos, neg) -> float:
    """P(pos > neg) + 0.5·P(pos = neg) (equivale al estadístico U de Mann-Whitney normalizado)."""
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    r = stats.rankdata(np.r_[pos, neg])
    return float((r[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def sens_espec(pos, neg, umbral):
    """Regla: positivo si valor >= umbral."""
    return float(np.mean(np.asarray(pos) >= umbral)), float(np.mean(np.asarray(neg) < umbral))


def umbral_youden(pos, neg):
    """Umbral que maximiza J = sensibilidad + especificidad − 1 (regla valor >= umbral).

    Candidatos: puntos medios entre valores consecutivos distintos. Empates en J: el de mayor especificidad.
    """
    v = np.unique(np.r_[pos, neg])
    cand = np.r_[v[0], (v[:-1] + v[1:]) / 2]
    mejor = None
    for u in cand:
        s, e = sens_espec(pos, neg, u)
        clave = (round(s + e - 1, 12), e)
        if mejor is None or clave > mejor[0]:
            mejor = (clave, float(u), s, e)
    return {"umbral": mejor[1], "sensibilidad": mejor[2], "especificidad": mejor[3], "j": mejor[0][0]}


def bootstrap_agrupado(grupos_pos: dict, grupos_neg: dict, pares_neg: dict, umbral: float,
                       n_boot: int, semilla: int) -> dict:
    """IC 95 % percentil de AUC, sensibilidad y especificidad remuestreando MODELOS.

    grupos_pos: {modelo: valor P}; pares_neg: {modelo: valor N2} (mismo modelo que su P, se remuestrean juntos);
    grupos_neg: {modelo: valor N1} (modelos independientes).
    """
    rng = np.random.default_rng(semilla)
    mp, mn = list(grupos_pos), list(grupos_neg)
    out = {"auc": [], "sensibilidad": [], "especificidad": []}
    for _ in range(n_boot):
        ip = rng.choice(len(mp), len(mp))
        pos = [grupos_pos[mp[i]] for i in ip]
        neg = [pares_neg[mp[i]] for i in ip if mp[i] in pares_neg]
        if mn:
            neg += [grupos_neg[mn[i]] for i in rng.choice(len(mn), len(mn))]
        s, e = sens_espec(pos, neg, umbral)
        out["auc"].append(auc(pos, neg))
        out["sensibilidad"].append(s)
        out["especificidad"].append(e)
    return {k: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] for k, v in out.items()}


def wilson(k: int, n: int, z: float = 1.959963984540054):
    """Intervalo de Wilson para una proporción k/n."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z**2 / n
    centro = (p + z**2 / (2 * n)) / den
    mitad = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / den
    return (float(max(0.0, centro - mitad)), float(min(1.0, centro + mitad)))
