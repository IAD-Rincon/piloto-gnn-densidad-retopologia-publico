"""Remallado en QUADS guiado por un campo de tamaño por vértice (Gmsh). Exploración, enmienda E-008."""
from __future__ import annotations

import numpy as np


def remallar_quads_gmsh(V, F, h, algoritmo: int = 8, recombinacion: int = 3, angulo_deg: float = 40.0,
                        hilos: int = 4, verboso: int = 0):
    """Devuelve (X, Q, T): vértices, quads y triángulos residuales.

    V, F: malla triangular manifold de entrada; h: longitud de arista objetivo por vértice.
    algoritmo: 8 = Frontal-Delaunay para quads, 11 = quasi-estructurado; recombinacion: 1 = Blossom, 3 = Blossom full-quad.
    """
    import gmsh

    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", verboso)
        # sin General.NumThreads: con varios hilos el mallado 1D se queda colgado en esta versión
        gmsh.model.add("m")
        s = gmsh.model.addDiscreteEntity(2)
        gmsh.model.mesh.addNodes(2, s, list(range(1, len(V) + 1)), np.asarray(V, float).ravel())
        gmsh.model.mesh.addElementsByType(s, 2, list(range(1, len(F) + 1)), (np.asarray(F) + 1).ravel())
        gmsh.model.mesh.classifySurfaces(np.radians(angulo_deg), True, True, np.pi)
        gmsh.model.mesh.createGeometry()
        gmsh.model.geo.synchronize()
        vista = gmsh.view.add("h")
        tri = np.hstack([V[F].transpose(0, 2, 1).reshape(len(F), 9), np.asarray(h)[F]])
        gmsh.view.addListData(vista, "ST", len(F), tri.ravel())
        campo = gmsh.model.mesh.field.add("PostView")
        gmsh.model.mesh.field.setNumber(campo, "ViewTag", vista)
        gmsh.model.mesh.field.setAsBackgroundMesh(campo)
        for k in ("MeshSizeExtendFromBoundary", "MeshSizeFromPoints", "MeshSizeFromCurvature"):
            gmsh.option.setNumber("Mesh." + k, 0)
        # cotas: evitan que un valor nulo del campo (punto fuera de la vista) dispare un refinamiento sin fin
        gmsh.option.setNumber("Mesh.MeshSizeMin", float(np.min(h)) * 0.5)
        gmsh.option.setNumber("Mesh.MeshSizeMax", float(np.max(h)) * 2.0)
        gmsh.option.setNumber("Mesh.Algorithm", algoritmo)
        gmsh.option.setNumber("Mesh.RecombineAll", 1)
        gmsh.option.setNumber("Mesh.RecombinationAlgorithm", recombinacion)
        gmsh.model.mesh.generate(2)
        tags, xyz, _ = gmsh.model.mesh.getNodes()
        idx = np.zeros(int(tags.max()) + 1, dtype=np.int64)
        idx[tags.astype(np.int64)] = np.arange(len(tags))
        X = xyz.reshape(-1, 3)
        Q, T = [], []
        for d, tg in gmsh.model.getEntities(2):
            tipos, _, nodos = gmsh.model.mesh.getElements(d, tg)
            for e, n in zip(tipos, nodos):
                if e == 3:
                    Q.append(idx[np.asarray(n, dtype=np.int64)].reshape(-1, 4))
                elif e == 2:
                    T.append(idx[np.asarray(n, dtype=np.int64)].reshape(-1, 3))
        Q = np.vstack(Q) if Q else np.zeros((0, 4), np.int64)
        T = np.vstack(T) if T else np.zeros((0, 3), np.int64)
        return X, Q, T
    finally:
        gmsh.finalize()


# ------------------------------------------------------------------ QuadriFlow modificado (escala por vértice)
def remallar_quads_quadriflow(V, F, caras: int, escala=None, limite_s: float = 300.0, dir_trabajo=None,
                              opciones=()):
    """QuadriFlow (terceros/quadriflow, parche terceros/quadriflow_piloto.patch).

    escala: multiplicador por vértice de la longitud de arista objetivo (1 = tamaño uniforme para `caras`);
    None = QuadriFlow original. Devuelve (X, caras_poligonales, info). Lanza RuntimeError si falla o excede el límite.
    """
    import subprocess
    import tempfile
    import time
    from pathlib import Path

    from .io_mallas import RAIZ
    from .poligonal import leer_obj_poligonal

    exe = RAIZ / "terceros/quadriflow/build/quadriflow"
    # el cargador de QuadriFlow numera los vértices por orden de primera aparición en las caras
    orden = np.asarray(F).ravel()
    _, primero = np.unique(orden, return_index=True)
    perm = orden[np.sort(primero)]
    inv = np.empty(len(V), dtype=np.int64)
    inv[:] = -1
    inv[perm] = np.arange(len(perm))
    Vo, Fo = np.asarray(V, float)[perm], inv[np.asarray(F)]
    tmp = None
    if dir_trabajo is None:
        tmp = tempfile.TemporaryDirectory()
        dir_trabajo = tmp.name
    d = Path(dir_trabajo)
    d.mkdir(parents=True, exist_ok=True)
    try:
        with open(d / "entrada.obj", "w") as f:
            np.savetxt(f, Vo, fmt="v %.17g %.17g %.17g")
            np.savetxt(f, Fo + 1, fmt="f %d %d %d")
        cmd = [str(exe), "-i", str(d / "entrada.obj"), "-o", str(d / "salida.obj"), "-f", str(int(caras)), *opciones]
        if escala is not None:
            np.savetxt(d / "escala.txt", np.asarray(escala, float)[perm], fmt="%.17g")
            cmd += ["-scale", str(d / "escala.txt")]
        t0 = time.perf_counter()
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=limite_s)
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"límite de tiempo ({limite_s:.0f} s)")
        seg = time.perf_counter() - t0
        if p.returncode != 0 or not (d / "salida.obj").exists():
            ultima = (p.stdout.strip().splitlines() or [""])[-1]
            raise RuntimeError(f"quadriflow código {p.returncode}: {ultima[:120]}")
        X, pol = leer_obj_poligonal(d / "salida.obj")
        return X, pol, {"segundos": seg}
    finally:
        if tmp is not None:
            tmp.cleanup()
