import sys, time, numpy as np, gmsh
from piloto.mallas_prueba import esfera
modo = sys.argv[1]
V, F = esfera(4); z = (V[:, 2] + 1) / 2; h = 0.04 + 0.16 * z
gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
gmsh.model.add("m"); s = gmsh.model.addDiscreteEntity(2)
gmsh.model.mesh.addNodes(2, s, list(range(1, len(V) + 1)), V.ravel())
gmsh.model.mesh.addElementsByType(s, 2, list(range(1, len(F) + 1)), (F + 1).ravel())
gmsh.model.mesh.classifySurfaces(np.radians(40), True, True, np.pi); gmsh.model.mesh.createGeometry()
gmsh.model.geo.synchronize()
if modo == "uniforme":
    gmsh.option.setNumber("Mesh.MeshSizeMin", 0.1); gmsh.option.setNumber("Mesh.MeshSizeMax", 0.1)
elif modo == "mathEval":
    f = gmsh.model.mesh.field.add("MathEval"); gmsh.model.mesh.field.setString(f, "F", "0.04+0.16*(z+1)/2")
    gmsh.model.mesh.field.setAsBackgroundMesh(f)
elif modo == "postview":
    v = gmsh.view.add("h")
    tri = np.hstack([V[F].transpose(0, 2, 1).reshape(len(F), 9), h[F]])
    gmsh.view.addListData(v, "ST", len(F), tri.ravel())
    f = gmsh.model.mesh.field.add("PostView"); gmsh.model.mesh.field.setNumber(f, "ViewTag", v)
    gmsh.model.mesh.field.setAsBackgroundMesh(f)
    print("campo en (0,0,1):", gmsh.model.mesh.field.getNumber(f, "ViewTag"), flush=True)
for k in ("MeshSizeExtendFromBoundary", "MeshSizeFromPoints", "MeshSizeFromCurvature"):
    gmsh.option.setNumber("Mesh." + k, 0)
gmsh.option.setNumber("Mesh.Algorithm", 8); gmsh.option.setNumber("Mesh.RecombineAll", 1); gmsh.option.setNumber("Mesh.RecombinationAlgorithm", 3)
t = time.time(); gmsh.model.mesh.generate(2)
tipos, _, nodos = gmsh.model.mesh.getElements(2)
print("RES", modo, {int(e): len(n) // (4 if e == 3 else 3) for e, n in zip(tipos, nodos)}, f"{time.time() - t:.1f}s", flush=True)
