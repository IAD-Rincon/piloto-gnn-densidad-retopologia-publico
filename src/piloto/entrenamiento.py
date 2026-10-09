"""Entrenamiento y evaluación de la Etapa A (GNN de densidad)."""
from __future__ import annotations

import time

import numpy as np
import torch
from scipy import stats

from . import verificacion as Vf
from .io_mallas import RAIZ
from .modelos import Red, n_parametros


def elegir_dispositivo(preferido: str = "mps") -> torch.device:
    if preferido == "mps" and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


class Datos:
    """Grafos de train y val en memoria del dispositivo, con características estandarizadas (estadísticos de train)."""

    def __init__(self, dispositivo, ruta=RAIZ / "derivados/gnn/dataset_train_val.pt"):
        d = torch.load(ruta, weights_only=False)
        self.norm = d["norm"]
        xm = torch.tensor(self.norm["x_media"])
        xs = torch.tensor(self.norm["x_desv"])
        self.dispositivo = dispositivo
        self.grafos = {"train": [], "val": []}
        for g in d["grafos"]:
            self.grafos[g["particion"]].append({
                "id": g["id"], "grupo": g["grupo"], "x": ((g["x"] - xm) / xs).to(dispositivo), "ei": g["ei"].to(dispositivo),
                "y": g["y"].to(dispositivo), "y_np": g["y"].numpy(), "curv_np": g["curv"].numpy(),
                "areas_np": g["areas"].numpy().astype(np.float64), "aristas_np": g["ei"][:, : g["ei"].shape[1] // 2].numpy().T})

    def lote(self, grafos, logB):
        """Concatena grafos; añade la columna log presupuesto estandarizada. Devuelve x, ei, y (estandarizada)."""
        n = self.norm
        xs, eis, ys, off = [], [], [], 0
        for g, lb in zip(grafos, logB):
            col = torch.full((g["x"].shape[0], 1), (lb - n["logB_media"]) / n["logB_desv"], device=self.dispositivo)
            xs.append(torch.cat([g["x"], col], dim=1))
            eis.append(g["ei"] + off)
            ys.append((g["y"] + lb - n["y_media"]) / n["y_desv"])
            off += g["x"].shape[0]
        return torch.cat(xs), torch.cat(eis, dim=1), torch.cat(ys)


@torch.no_grad()
def evaluar(modelo, datos: Datos, presupuestos, umbrales, particion="val"):
    """Por pieza: Spearman y MAE del log de la densidad (predicción renormalizada al presupuesto), y verificador."""
    modelo.eval()
    n = datos.norm
    filas = []
    for g in datos.grafos[particion]:
        rhos, maes, acept = [], [], []
        for B in presupuestos:
            lb = float(np.log(B))
            x, ei, _ = datos.lote([g], [lb])
            pred = (modelo(x, ei) * n["y_desv"] + n["y_media"]).float().cpu().numpy().astype(np.float64)
            pred = pred - np.log(np.sum(np.exp(pred) * g["areas_np"])) + lb          # renormaliza al presupuesto
            real = g["y_np"].astype(np.float64) + lb
            rhos.append(stats.spearmanr(pred, real)[0])
            maes.append(float(np.abs(pred - real).mean()))
            acept.append(Vf.verificar(np.exp(pred), g["areas_np"], g["aristas_np"], umbrales)[0])
        filas.append({"id": g["id"], "grupo": g["grupo"], "rho": float(np.mean(rhos)), "mae": float(np.mean(maes)),
                      "aceptado": float(np.mean(acept))})
    return filas


def resumen(filas):
    rho = np.array([f["rho"] for f in filas])
    por_grupo = {}
    for f in filas:
        por_grupo.setdefault(f["grupo"], []).append(f["rho"])
    return {"rho_val": float(rho.mean()), "mae_val": float(np.mean([f["mae"] for f in filas])),
            "rho_val_por_grupo": float(np.mean([np.mean(v) for v in por_grupo.values()])),
            "pct_mapas_validos": float(100 * np.mean([f["aceptado"] for f in filas]))}


def entrenar(datos: Datos, arquitectura, lr, ancho, epocas, semilla, cfg, umbrales, guardar_estado=False):
    """Una corrida. Devuelve dict con métricas de la mejor época (por rho en val), tiempo y dispositivo."""
    disp = datos.dispositivo
    torch.manual_seed(semilla)
    rng = np.random.default_rng(semilla)
    modelo = Red(arquitectura, len(cfg["caracteristicas"]), ancho, cfg["capas"], cfg["gat_cabezas"], cfg["dropout"]).to(disp)
    opt = torch.optim.Adam(modelo.parameters(), lr=lr, weight_decay=cfg["optimizador"]["weight_decay"])
    tr, logBs = datos.grafos["train"], np.log(np.array(cfg["presupuestos"], float))
    mejor, hist, t0, t_eval = None, [], time.perf_counter(), 0.0
    for ep in range(1, epocas + 1):
        modelo.train()
        orden = rng.permutation(len(tr))
        perdida, nb = 0.0, 0
        for i in range(0, len(tr), cfg["lote_grafos"]):
            gs = [tr[k] for k in orden[i:i + cfg["lote_grafos"]]]
            x, ei, y = datos.lote(gs, rng.choice(logBs, len(gs)))
            opt.zero_grad()
            l = torch.nn.functional.mse_loss(modelo(x, ei), y)
            l.backward()
            opt.step()
            perdida += float(l.detach())
            nb += 1
        if ep % cfg["evaluar_cada"] == 0 or ep == epocas:
            te = time.perf_counter()
            filas = evaluar(modelo, datos, cfg["presupuestos"], umbrales)
            r = resumen(filas)
            t_eval += time.perf_counter() - te
            hist.append({"epoca": ep, "perdida_train": perdida / nb, **r})
            if mejor is None or r["rho_val"] > mejor["rho_val"]:
                mejor = {"epoca": ep, **r, "por_pieza": filas}
                if guardar_estado:
                    mejor["estado"] = {k: v.detach().cpu().clone() for k, v in modelo.state_dict().items()}
    total = time.perf_counter() - t0
    return {"arquitectura": arquitectura, "lr": lr, "ancho": ancho, "epocas": epocas, "semilla": semilla,
            "parametros": n_parametros(modelo), "dispositivo": str(disp), "segundos_total": total,
            "segundos_entrenamiento": total - t_eval, "mejor_epoca": mejor["epoca"],
            **{k: mejor[k] for k in ("rho_val", "mae_val", "rho_val_por_grupo", "pct_mapas_validos")},
            "historial": hist, "por_pieza": mejor["por_pieza"], "estado": mejor.get("estado")}
