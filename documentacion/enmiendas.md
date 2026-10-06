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
