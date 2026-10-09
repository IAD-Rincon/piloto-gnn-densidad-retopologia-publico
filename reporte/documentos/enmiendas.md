# Enmiendas al protocolo

Cada enmienda registra qué cambia, por qué, quién la aprobó y cuándo. Ninguna se decide después de ver `test_proxy` o `test_real`.

## E-001 · N de muestras para E95 = 100,000 (2026-10-06)

- **Protocolo:** "Propón el N mínimo con CV < 1 %."
- **Resultado de la Fase 0:** el N mínimo que cumple es 10,000 (CV máx. 0.907 %); con 100,000 el CV máx. es 0.270 % y el tiempo medio 0.043 s por evaluación (`metricas/fase0_repetibilidad_seleccion.json`).
- **Cambio:** se fija N = 100,000 muestras por dirección para todas las fases siguientes (`config/metricas.yaml`).
- **Justificación:** 10,000 cumple el criterio con poco margen y solo se probó en mallas procedurales suaves; el costo de 100,000 es despreciable.
- **Momento:** antes de descargar cualquier dato de Objaverse y antes de definir particiones.
- **Propuesta:** Claude Code (sesión). **Aprobación:** Iván Rincón, en la sesión del 2026-10-06 ("Haz los experimentos con las recomendaciones que me hiciste").

## E-002 · Los reportes viven en `reportes/` (2026-10-06)

- **Protocolo:** `analisis/reporte_datos.md`, `analisis/fase0_reporte.md`, `analisis/reporte_piloto.md`.
- **Cambio:** todos los reportes en Markdown van en `reportes/` (`reportes/reporte_datos.md`, `reportes/faseN_reporte.md`, `reportes/reporte_piloto.md`). Scripts, tablas y figuras siguen en `analisis/`.
- **Justificación:** instrucción de Iván Rincón en la sesión del 2026-10-06. No afecta datos ni resultados.

### Adenda a E-001 (2026-10-06): justificación con datos

No cambia la decisión (N = 100,000). Además de la dispersión, un N bajo desplaza hacia arriba la E95 media. Sesgo relativo de la E95 media respecto a la media con N = 500,000 (`metricas/fase0_sesgo_n.csv`, calculado de `metricas/fase0_repetibilidad_resumen.csv`):

| malla | N = 10k | N = 50k | N = 100k |
|---|---|---|---|
| toro | +1.046 % | −0.017 % | +0.172 % |
| esfera | +0.481 % | +0.205 % | +0.090 % |
| blob | +0.424 % | +0.112 % | +0.229 % |

Con N = 10,000 el sesgo llega a +1.05 % (toro), del mismo orden que el CV; con N = 100,000 es < 0.25 % en las tres mallas. Pedida por Iván Rincón (corrección C0).

## E-003 · Excluir el estilo "scanned" (2026-10-06)

- **Protocolo:** no menciona el estilo.
- **Cambio:** filtro `style != "scanned"` (Objaverse++) en el embudo previo, después de `sin is_transparent` (`config/fase1.yaml`, bloque `filtros_anotacion_v2`).
- **Justificación (Iván Rincón):** un escaneo decimado no tiene topología de artista y contaminaría la etiqueta de densidad.
- **Efecto:** candidatos 178,219 → 155,549 (`metricas/fase1_embudo_previo.csv` vs `metricas/fase1_embudo_previo_v2.csv`). El embudo v1 se conserva.
- **Nota:** los 7 "scanned" del lote de 50 se conservan como control negativo de la calibración del proxy (E-005).
- **Calidad (C4, sin enmienda):** se mantiene `score >= 2`; con `score == 3` quedarían 110,478 candidatos (columna informativa `n_si_score_3` del embudo v2).
- **Decisión:** Iván Rincón, correcciones del 2026-10-06, antes de definir particiones.

## E-004 · "Componente principal" en lugar de "una sola componente" (2026-10-06)

- **Protocolo:** "una sola componente conectada, manifold o reparable sin cambiar la forma".
- **Cambio:** una malla pasa si su componente conexa de mayor área, tras fusionar vértices y quitar caras duplicadas/degeneradas, cubre al menos `umbral_area_principal` del área total. Solo esa componente sigue en el flujo (malla densa, etiqueta, grafo); las demás se descartan y se cuentan. La componente principal debe ser manifold o reparable con E95(antes, después) ≤ `tol_e95_reparacion` = 1e-4 (`src/piloto/componentes.py`, `config/fase1.yaml`).
- **Justificación (Iván Rincón):** en el lote de 50 solo 8 mallas tenían una sola componente (mediana: 13 componentes).
- **Umbral:** `umbral_area_principal` = 0.75 es TENTATIVO. Lo fija Iván con la sensibilidad de `metricas/fase1_sensibilidad_componentes.csv`; la decisión se anexará aquí.
- **Decisión:** Iván Rincón, correcciones del 2026-10-06, antes de definir particiones.

## E-005 · Proxy de quads en lugar de la proporción de quads original (2026-10-06) — NO ADOPTADO

- **Protocolo:** "proporción de quads > 0.8 (lee la malla con sus caras poligonales originales)".
- **Problema:** los GLB de Objaverse 1.0 solo contienen triángulos (lote de 50: 100 % de las caras).
- **Propuesta evaluada:** proxy = fracción de caras quad tras fusión de vértices + `tris_convert_to_quads` de Blender sobre la componente principal.
- **Calibración (C3), parámetros fijados antes de correr en `config/fase1_proxy.yaml`:** P = 20 mallas quad sintéticas (por instrucción de Iván del 2026-10-06: "probemos con puros datos sintéticos, después revisamos con otro dataset"; `referencias/control_quads/` está vacía); N1 = 20 objetos "scanned"; N2 = las mismas 20 formas de P remalladas isotrópicamente. Criterio prefijado: AUC ≥ 0.90 en P vs (N1 ∪ N2) y especificidad ≥ 0.85 en el umbral de Youden, con la configuración por defecto de Blender (40°/40°).
- **Resultado:** el criterio NO se cumple. Configuración primaria: AUC = 0.644, especificidad = 0.725 en el umbral de Youden (0.789). Alternativas: estricta (25°/25°) AUC = 0.771; permisiva (60°/60°) AUC = 0.781. Fuente: `metricas/fase1_calibracion_proxy_resumen.json`.
- **Estado:** el proxy no se usa como filtro. Conforme a la instrucción de C3, no se propuso otro proxy. El filtro de quads queda sin sustituto hasta que Iván decida (ver Pendientes del reporte de datos). C5 y C6 quedan en espera.

## E-006 · Fuentes que conservan quads en lugar de Objaverse 1.0 / Objaverse++ (2026-10-08) — PROPUESTA, lote piloto hecho

- **Protocolo:** conjunto proxy de Objaverse++ / Objaverse 1.0 (GLB).
- **Problema:** los GLB solo contienen triángulos y el proxy de quads no pasó la calibración (E-005).
- **Cambio propuesto:** usar fuentes cuyos archivos conservan las caras poligonales del artista y aplicar el filtro de quads del protocolo tal cual (quads / caras de la componente principal > 0.8):
  1. Poly Haven (CC0; `.blend`), 2. Blender Human Base Meshes (CC0; `.blend`), 3. Objaverse-XL, parte de GitHub (`.obj` y `.fbx`; licencia del repositorio).
- **Instrucción de Iván (2026-10-08):** "Usa los datasets que mejor se adapten a lo que necesitamos". La selección de fuentes es de Claude Code.
- **Parámetros** (`config/fase1_fuentes_quads.yaml`, fijados antes de descargar): quads > 0.8; caras poligonales de la componente principal en [1,000, 30,000]; `umbral_area_principal` = 0.75 (sigue TENTATIVO); reparación con E95 ≤ 1e-4.
- **Desviaciones que implica y que requieren confirmación:** (a) en Objaverse-XL/GitHub no existen las anotaciones de calidad, escena, multiobjeto ni transparencia de Objaverse++; (b) las licencias de GitHub no son CC-BY/CC0 en su mayoría: se propone admitir licencias permisivas (MIT, Apache-2.0, BSD, Unlicense, CC0, CC-BY); (c) no se abren `.blend` de repositorios arbitrarios.
- **Resultado del lote piloto:** `metricas/fase1_fuentes_quads_resumen.json`. Pasan todos los filtros: Poly Haven 71/509, Human Base Meshes 11/382 objetos, Objaverse-XL/GitHub 3/47.
- **Estado:** pendiente de aprobación de Iván antes de la descarga masiva.

### Adenda a E-006 (2026-10-08): aprobada para pruebas

Iván Rincón, sesión del 2026-10-08: "Hagamos pruebas con lo que se pueda." Se adoptan Poly Haven, Human Base Meshes y Objaverse-XL/GitHub (`.obj`/`.fbx`) con licencias CC0, CC-BY, MIT, Apache-2.0, BSD y Unlicense. Human Base Meshes entra al conjunto (no se reservó como control). La descarga de Objaverse-XL se detuvo en la primera tanda (3,000 archivos intentados) al superar la meta de 500 piezas. Licencia, autor, URL y SHA-256 de cada original: `grupos/identidad.csv`, `grupos/xl_descargas.csv`, `grupos/fuentes_quads_manifiesto.csv`.

## E-007 · La unidad es la pieza (componente conexa) (2026-10-08)

- **Sustituye a:** E-004 (componente principal) y al filtro "una sola componente" del protocolo. `umbral_area_principal` deja de existir.
- **Instrucción de Iván Rincón (2026-10-08):** "El objetivo de ahora mismo es un remesher de una sola malla; si hay objetos con varias piezas, hay que separarlos y usarlos como individuales."
- **Regla:** cada archivo se separa en componentes conexas (tras fusionar vértices y quitar caras duplicadas/degeneradas). Cada pieza se evalúa por separado: caras poligonales en [1,000, 30,000], quads/caras > 0.8 y manifold. Las piezas de un mismo archivo o autor quedan en el mismo grupo de identidad y nunca se reparten entre particiones.
- **Decisiones de implementación (Claude Code), fijadas en YAML antes de correr:** (a) solo se aceptan piezas ya manifold, sin reparación, para conservar sus caras poligonales (más estricto que "o reparable" del protocolo); (b) la malla densa debe tener una sola componente, 100k–200k triángulos y E95 densa-artista ≤ 0.02 (`config/fase1_densa.yaml`); (c) casi-duplicados por histograma D2 (1,000,000 pares, 32 intervalos, distancia L1 < 0.03).
- **Consecuencia para el diseño:** la unidad independiente pasa de "modelo 3D" a "grupo de identidad"; las piezas son observaciones anidadas en su grupo.

## E-008 · Remallador en quads: QuadriFlow modificado en lugar de `remesh_sizing` (2026-10-08)

- **Protocolo:** remallado isotrópico de CGAL (triángulos) con campo de tamaño; "el remallador produce triángulos, no quads" figuraba como limitación.
- **Cambio:** el remallado determinista de las fases 2 y 4 se hace con QuadriFlow (commit `810b7a0`) más `terceros/quadriflow_piloto.patch`, que añade un multiplicador de tamaño por vértice. `remesh_sizing` se conserva en el repositorio pero no se usa en el diseño.
- **Instrucciones de Iván Rincón (2026-10-08):** "Vámonos directo con los quads"; "Probemos con modificar quadriflow"; "Continuemos con las recomendaciones que das" (la recomendación era adoptarlo y medir antes cuánto del mapa ORÁCULO se traduce en densidad real).
- **Evidencia previa:** 24/24 corridas terminadas en 8 piezas reales, 100 % quads, 96.9–99.9 % de vértices regulares; Gmsh terminó 8/16 (`metricas/explora_quads_quadriflow.csv`, `metricas/explora_quads_gmsh.csv`).
- **Consecuencias:** (a) el presupuesto se cuenta en quads; (b) la conversión densidad → tamaño pasa a ser un multiplicador s = √(densidad uniforme / densidad) y la calibración ajusta el número de caras pedido a QuadriFlow; (c) las respuestas de forma de cara se calculan sobre quads (relación de aspecto de aristas) y se añade la fracción de vértices regulares; (d) QuadriFlow sigue el mapa solo en parte, lo que se cuantifica en la Fase 2 antes de entrenar.
- **Momento:** antes de calcular etiquetas, mapas o cualquier resultado sobre val o test.
