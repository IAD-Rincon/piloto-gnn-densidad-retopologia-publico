"""C1 + C4: embudo previo v2 (excluye style == scanned). No toca los archivos v1.

Escribe metricas/fase1_embudo_previo_v2.csv y grupos/candidatos_anotacion_v2.csv.gz
"""
import pandas as pd

from piloto.datos import cargar_objaverse_pp, cargar_tabla_objaverse
from piloto.io_mallas import RAIZ, cargar_yaml

f = cargar_yaml("config/fase1.yaml")["filtros_anotacion_v2"]
pp, ov = cargar_objaverse_pp(), cargar_tabla_objaverse()
pasos = [("Objaverse 1.0 (anotaciones)", len(ov), None), ("Objaverse++ (anotados)", len(pp), int((pp["score"] == 3).sum()))]
df = pp.merge(ov, on="uid", how="inner")


def paso(nombre, mascara):
    global df
    if mascara is not None:
        df = df[mascara]
    pasos.append((nombre, len(df), int((df["score"] == 3).sum())))


paso("en ambas tablas", None)
paso(f"calidad: score >= {f['score_min']}", df["score"] >= f["score_min"])
for c in f["excluir"]:
    paso(f"sin {c}", ~df[c])
paso(f"estilo no en {f['excluir_estilos']}", ~df["style"].isin(f["excluir_estilos"]))
paso(f"licencia en {f['licencias']}", df["licencia"].isin(f["licencias"]))
paso(f"prefiltro caras_meta en [{f['caras_meta_min']}, {f['caras_meta_max']}]",
     df["caras_meta"].between(f["caras_meta_min"], f["caras_meta_max"]))
emb = pd.DataFrame(pasos, columns=["filtro", "n", "n_si_score_3"])
emb.to_csv(RAIZ / "metricas/fase1_embudo_previo_v2.csv", index=False)
df.sort_values("uid").reset_index(drop=True).to_csv(RAIZ / "grupos/candidatos_anotacion_v2.csv.gz", index=False)
print(emb.to_string(index=False))
print(df["style"].value_counts().to_string())
