"""Proxy de quads: fracción de caras que quedan como quads tras `tris_convert_to_quads` de Blender."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .io_mallas import RAIZ, entorno

CONFIG_BLENDER_DEFECTO = {"defecto": {"face_threshold_deg": 40.0, "shape_threshold_deg": 40.0,
                                      "topology_influence": 0.0}}


def medir_proxy(mallas: dict, dir_trabajo, configs: dict | None = None) -> dict:
    """mallas: {id: ruta_ply (triangular, vértices fusionados)}. Devuelve {id: {config: {..., 'proxy': q/caras}}}."""
    configs = configs or CONFIG_BLENDER_DEFECTO
    d = Path(dir_trabajo)
    d.mkdir(parents=True, exist_ok=True)
    (d / "proxy_entrada.json").write_text(json.dumps({"mallas": {k: str(v) for k, v in mallas.items()},
                                                      "configs": configs}))
    # --factory-startup: sin complementos ni preferencias del usuario
    p = subprocess.run([entorno()["blender"], "-b", "--factory-startup", "--python", str(RAIZ / "src/blender/quads_proxy_malla.py"), "--",
                        str(d / "proxy_entrada.json"), str(d / "proxy_salida.json")], capture_output=True, text=True)
    (d / "proxy_blender.log").write_text(p.stdout + p.stderr)
    res = json.loads((d / "proxy_salida.json").read_text())
    for por_cfg in res.values():
        for r in por_cfg.values():
            if "error" not in r:
                r["proxy"] = r["quads"] / r["caras"] if r["caras"] else float("nan")
    return res
