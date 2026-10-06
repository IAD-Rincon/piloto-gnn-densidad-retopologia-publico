"""Registra versiones del entorno: environment.lock, pip_freeze.txt y prueba de humo de PyG en MPS."""
import json
import platform
import subprocess
import sys
from importlib import metadata

import torch
import yaml

from piloto.io_mallas import RAIZ, entorno
from piloto.remallado import version_remesh_sizing
from piloto.reporte import ahora


def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()


def humo_mps():
    from torch_geometric.nn import GATConv, GCNConv, SAGEConv
    from torch_geometric.utils import scatter

    res = {"mps_disponible": bool(torch.backends.mps.is_available())}
    if not res["mps_disponible"]:
        return res
    d = torch.device("mps")
    torch.manual_seed(0)
    x = torch.randn(2000, 12, device=d)
    ei = torch.randint(0, 2000, (2, 12000), device=d)
    for C in (GCNConv, SAGEConv, GATConv):
        try:
            m = C(12, 32).to(d)
            y = m(x, ei)
            y.sum().backward()
            res[C.__name__] = "ok en MPS (forward+backward)"
        except Exception as e:  # se registra tal cual; ese operador correría en CPU
            res[C.__name__] = f"FALLO en MPS: {e!r}"[:300]
    for red in ("sum", "mean", "max"):
        try:
            scatter(x, ei[0, :2000], dim=0, dim_size=2000, reduce=red).sum().item()
            res[f"scatter_{red}"] = "ok en MPS"
        except Exception as e:
            res[f"scatter_{red}"] = f"FALLO en MPS: {e!r}"[:300]
    return res


if __name__ == "__main__":
    ent = entorno()
    paquetes = ["numpy", "scipy", "trimesh", "pymeshlab", "libigl", "potpourri3d", "torch", "torch_geometric",
                "pandas", "statsmodels", "pingouin", "matplotlib", "pyyaml", "objaverse", "pytest"]
    lock = {
        "registrado": ahora(),
        "equipo": {"chip": sh("sysctl", "-n", "machdep.cpu.brand_string"),
                   "ram_gb": int(sh("sysctl", "-n", "hw.memsize")) // 2**30,
                   "so": f"macOS {platform.mac_ver()[0]} ({sh('sw_vers', '-buildVersion')})",
                   "arquitectura": platform.machine()},
        "python": sys.version.split()[0],
        "paquetes": {p: metadata.version(p) for p in paquetes},
        "homebrew": dict(l.split() for l in sh("brew", "list", "--versions", "cgal", "boost", "eigen", "gmp", "mpfr", "cmake").splitlines()),
        "compilador": sh("clang++", "--version").splitlines()[0],
        "remesh_sizing": version_remesh_sizing(),
        "blender": {"ruta": ent["blender"], "version": sh(ent["blender"], "--version").splitlines()[0]},
        "mps": humo_mps(),
    }
    (RAIZ / "environment.lock").write_text(yaml.safe_dump(lock, allow_unicode=True, sort_keys=False))
    (RAIZ / "pip_freeze.txt").write_text(sh(sys.executable, "-m", "pip", "freeze") + "\n")
    print(yaml.safe_dump(lock, allow_unicode=True, sort_keys=False))
