import numpy as np
from piloto.mallas_prueba import esfera
from piloto.remallado_quads import remallar_quads_quadriflow
V, F = esfera(5); z = (V[:, 2] + 1) / 2
for nombre, esc in (("original", None), ("escala=1", np.ones(len(V))), ("gradiente 0.5-1.5", 0.5 + z), ("gradiente 0.4-2.0", 0.4 + 1.6 * z)):
    try:
        X, pol, info = remallar_quads_quadriflow(V, F, 2000, esc, limite_s=120)
        lados = np.array([len(c) for c in pol]); Q = np.array([c for c in pol if len(c) == 4])
        e = np.linalg.norm(X[Q] - X[np.roll(Q, -1, axis=1)], axis=2); zm = X[Q].mean(1)[:, 2]
        val = np.unique(Q, return_counts=True)[1]
        print(f"RES {nombre}: caras {len(pol)} quads {(lados==4).sum()} otras {(lados!=4).sum()} | arista z<-0.5 {np.median(e[zm<-0.5]):.3f} z>0.5 {np.median(e[zm>0.5]):.3f} | "
              f"radio medio {np.linalg.norm(X,axis=1).mean():.3f} | vértices regulares (valencia 4) {100*(val==4).mean():.1f} % | {info['segundos']:.1f} s", flush=True)
    except Exception as ex:
        print("RES", nombre, "FALLO", ex, flush=True)
