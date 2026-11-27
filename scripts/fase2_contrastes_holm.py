"""Fase 2 (val): contrastes de E95 con corrección de Holm y tabla descriptiva de E95 por mapa y presupuesto.

Solo lee metricas/fase2_calibracion_val.csv (val) y grupos/identidad.csv (columnas id, grupo).
Reproduce primero metricas/fase2_val_contrastes_e95.csv y ..._sensibilidad.csv y se detiene si no coinciden.

Escribe:
  metricas/fase2_val_contrastes_e95_holm.csv   nueve contrastes × {todas, solo válidas}, p exacto y p de Holm
  metricas/fase2_val_e95_descriptiva.csv       E95 por mapa × presupuesto: mediana, cuartiles, corridas, no válidas, ±5 %

Regla de emparejamiento (la misma con la que se generaron los dos CSV existentes): para cada presupuesto,
entran las piezas con las tres corridas (UNI, CURV, ORÁCULO) terminadas; en "solo válidas", además, con las
tres mallas válidas. El cociente es E95(mapa a) / E95(mapa b) de la misma pieza; por grupo de identidad se toma
la mediana del log-cociente; Wilcoxon de rangos con signo, bilateral y exacto, sobre esas medianas de grupo.
Holm se aplica sobre los nueve contrastes de cada conjunto por separado.
"""
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon
from statsmodels.stats.multitest import multipletests

from piloto.io_mallas import RAIZ

MAPAS = ("UNI", "CURV", "ORACULO")
CONTRASTES = (("CURV", "UNI"), ("ORACULO", "CURV"), ("ORACULO", "UNI"))
PRESUPUESTOS = (2000, 5000, 10000)

cal = pd.read_csv(RAIZ / "metricas/fase2_calibracion_val.csv")
grupos = pd.read_csv(RAIZ / "grupos/identidad.csv", usecols=["id", "grupo", "particion"])
cal = cal.merge(grupos, on="id", how="left", validate="many_to_one")
assert (cal["particion"] == "val").all(), "hay corridas fuera de val"
cal["terminada"] = cal["fallo"].isna()
cal["valida"] = cal["valida"].astype("boolean").fillna(False).astype(bool)


def contraste(B, a, b, solo_validas):
    d = cal[cal["presupuesto"] == B]
    usable = d["terminada"] & (d["valida"] if solo_validas else True)
    u = d.assign(u=usable).pivot(index="id", columns="mapa", values="u").reindex(columns=MAPAS).fillna(False)
    ids = u.index[u.all(axis=1)]
    w = d[d["id"].isin(ids)].pivot(index="id", columns="mapa", values="e95")
    g = np.log(w[a] / w[b]).groupby(grupos.set_index("id").loc[w.index, "grupo"]).median()
    assert (g != 0).all() and g.nunique() == len(g), "ceros o empates: el p exacto no aplica tal cual"
    p = wilcoxon(g.to_numpy(), alternative="two-sided", method="exact").pvalue
    return {"piezas": len(w), "grupos": len(g), "mediana_cociente_grupo": float(np.exp(g.median())),
            "frac_grupos_a_menor": float((g < 0).mean()), "p_wilcoxon_exacto": float(p)}


filas = []
for conjunto, sv in (("todas", False), ("solo válidas", True)):
    bloque = [{"conjunto": conjunto, "presupuesto": B, "contraste": f"{a}/{b}", **contraste(B, a, b, sv)}
              for a, b in CONTRASTES for B in PRESUPUESTOS]
    p_holm = multipletests([f["p_wilcoxon_exacto"] for f in bloque], method="holm")[1]
    for f, ph in zip(bloque, p_holm):
        f["p_holm_9"] = float(ph)
    filas += bloque
holm = pd.DataFrame(filas)

# Comprobación contra los CSV existentes (mismo cálculo, sin redondeo en el principal).
orig = pd.read_csv(RAIZ / "metricas/fase2_val_contrastes_e95.csv")
orig["contraste"] = orig["contraste"].str.replace(" vs ", "/")
m = holm[holm["conjunto"] == "todas"].merge(orig, on=["presupuesto", "contraste"])
assert len(m) == 9
assert (m["piezas_x"] == m["piezas_y"]).all() and (m["grupos_x"] == m["grupos_y"]).all()
assert np.allclose(m["mediana_cociente_grupo"], m["mediana_cociente_por_grupo"], rtol=1e-12)
assert np.allclose(m["p_wilcoxon_exacto"], m["wilcoxon_p_por_grupo"], rtol=1e-12)
sen = pd.read_csv(RAIZ / "metricas/fase2_val_contrastes_e95_sensibilidad.csv").rename(columns={"B": "presupuesto"})
m = holm.merge(sen, on=["conjunto", "presupuesto", "contraste"])
assert len(m) == 18
assert (m["piezas_x"] == m["piezas_y"]).all() and (m["grupos_x"] == m["grupos_y"]).all()
assert np.allclose(m["mediana_cociente_grupo"].round(3), m["cociente_mediano_grupo"])
assert np.allclose(m["p_wilcoxon_exacto"].round(4), m["p_wilcoxon"])
holm.to_csv(RAIZ / "metricas/fase2_val_contrastes_e95_holm.csv", index=False)

# Tabla descriptiva: una E95 por pieza en cada mapa × presupuesto (incluye mallas no válidas, como el resumen original).
desc = []
for mapa in MAPAS:
    for B in PRESUPUESTOS:
        d = cal[(cal["mapa"] == mapa) & (cal["presupuesto"] == B)]
        t = d[d["terminada"]]
        q25, q50, q75 = t["e95"].quantile([0.25, 0.5, 0.75])
        dentro = t["error_presupuesto"].abs() <= 0.05
        assert (dentro == t["dentro_tolerancia"].astype(bool)).all()
        desc.append({"mapa": mapa, "presupuesto": B, "corridas": len(d), "terminadas": len(t),
                     "no_validas": int((~t["valida"]).sum()), "e95_mediana": q50, "e95_q25": q25, "e95_q75": q75,
                     "e95_ric": q75 - q25, "pct_dentro_5": 100 * dentro.mean()})
desc = pd.DataFrame(desc)
assert desc["corridas"].sum() == 765 and desc["terminadas"].sum() == 763 and desc["no_validas"].sum() == 46
desc.to_csv(RAIZ / "metricas/fase2_val_e95_descriptiva.csv", index=False)

pd.set_option("display.width", 250)
print(holm.to_string(index=False))
print(desc.to_string(index=False))
