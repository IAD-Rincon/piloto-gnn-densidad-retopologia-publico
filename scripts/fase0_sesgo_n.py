"""C0: sesgo relativo de la E95 media por N respecto a N = 500,000 (Fase 0).

Lee metricas/fase0_repetibilidad_resumen.csv → metricas/fase0_sesgo_n.csv
"""
import pandas as pd

from piloto.io_mallas import RAIZ

res = pd.read_csv(RAIZ / "metricas/fase0_repetibilidad_resumen.csv")
ref = res[res["n_muestras"] == 500000].set_index("malla")["e95_media"]
res["e95_media_500k"] = res["malla"].map(ref)
res["sesgo_rel_pct"] = 100 * (res["e95_media"] - res["e95_media_500k"]) / res["e95_media_500k"]
out = res[["malla", "n_muestras", "e95_media", "e95_media_500k", "sesgo_rel_pct", "e95_cv_pct"]]
out.to_csv(RAIZ / "metricas/fase0_sesgo_n.csv", index=False)
print(out.to_string(index=False))
