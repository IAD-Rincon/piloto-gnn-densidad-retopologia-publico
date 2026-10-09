import sys, time
import numpy as np
from piloto.mallas_prueba import esfera
from piloto.remallado_quads import remallar_quads_gmsh
alg, rec, sub = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
V, F = esfera(sub); z = (V[:, 2] + 1) / 2; h = 0.04 + 0.16 * z
t = time.time()
X, Q, T = remallar_quads_gmsh(V, F, h, alg, rec, verboso=int(sys.argv[4]) if len(sys.argv) > 4 else 0)
e = np.linalg.norm(X[Q[:, 0]] - X[Q[:, 1]], axis=1); zm = X[Q].mean(1)[:, 2]
print(f"RES alg {alg} recomb {rec} sub {sub}: quads {len(Q)} tris {len(T)} arista z<-0.6 {np.median(e[zm < -0.6]):.3f} z>0.6 {np.median(e[zm > 0.6]):.3f} t {time.time() - t:.1f}s", flush=True)
