"""Medición de velocidad por época (GPU MPS vs CPU). Resultado en metricas/fase3_velocidad.csv."""
import os, sys, time
import pandas as pd, torch
from piloto import entrenamiento as E
from piloto.io_mallas import RAIZ, cargar_yaml
cfg = cargar_yaml("config/fase3.yaml"); um = cargar_yaml("config/fase2_verificador.yaml")
c = dict(cfg); c["evaluar_cada"] = 99
filas = []
def medir(D, disp, arq, lote, epocas):
    cc = dict(c); cc["lote_grafos"] = lote
    r = E.entrenar(D, arq, 1e-3, 128, epocas, 0, cc, um)
    f = {"dispositivo": disp, "arquitectura": arq, "lote_grafos": lote, "epocas_medidas": epocas,
         "s_por_epoca": r["segundos_entrenamiento"] / epocas, "carga_1min": os.getloadavg()[0]}
    filas.append(f); print(f, flush=True)
D = E.Datos(torch.device("mps"))
medir(D, "mps", "MLP", 8, 1)                      # calentamiento (se descarta)
filas.clear()
for lote in (8, 32):
    for arq in cfg["arquitecturas"]:
        medir(D, "mps", arq, lote, 2)
del D
D = E.Datos(torch.device("cpu"))
for arq in ("MLP", "GCN"):
    medir(D, "cpu", arq, 8, 1)
pd.DataFrame(filas).to_csv(RAIZ / "metricas/fase3_velocidad.csv", index=False)
