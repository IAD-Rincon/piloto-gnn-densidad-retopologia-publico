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
