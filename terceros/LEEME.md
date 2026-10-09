# Código de terceros

## QuadriFlow modificado (exploración E-008)

- Origen: https://github.com/hjwdzh/QuadriFlow, commit `810b7a0967c35b0dc85b4464e3835e26a756c967` (2019-12-07). Licencia MIT (`terceros/quadriflow/LICENSE.txt`).
- Parche del piloto: `terceros/quadriflow_piloto.patch` (5 archivos; los cambios llevan la marca `[piloto]`).
- Qué añade: la opción `-scale <archivo>`, con un multiplicador por vértice de la longitud de arista objetivo (1 = tamaño uniforme para el número de caras pedido con `-f`). La escala dada sustituye a la estimación por curvatura de `-adaptive` y se usa también al calcular el mapa entero. Sin `-scale`, el resultado es idéntico al original.
- También corrige la interpolación de la escala al subdividir aristas (el original usaba el operador coma).
- Los vértices del archivo de escala van en el orden en que QuadriFlow carga la malla (primera aparición en las caras); `piloto.remallado_quads.remallar_quads_quadriflow` hace esa reordenación.

Reconstrucción:

```bash
git clone --recursive https://github.com/hjwdzh/QuadriFlow.git terceros/quadriflow
cd terceros/quadriflow && git checkout 810b7a0967c35b0dc85b4464e3835e26a756c967 && git apply ../quadriflow_piloto.patch
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DEIGEN_INCLUDE_DIR=/opt/homebrew/include/eigen3 -DEIGEN_INCLUDE_DIRS=/opt/homebrew/include/eigen3 -DBUILD_FREE_LICENSE=ON
cmake --build build -j
```
