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
