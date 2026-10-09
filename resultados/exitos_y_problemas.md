# Éxitos y problemas del piloto hasta el 2026-10-08

Balance de lo ocurrido en las fases 0 y 1 y en la exploración de quads, para alimentar el reporte formal y la bitácora. Cada cifra viene de `reportes/reporte_datos.md`; entre paréntesis va el archivo fuente. Estado del código: commit `6105ca6`.

**Estado general:** Fase 0 cerrada. Fase 1 cerrada con un conjunto distinto al del protocolo (enmiendas E-003 a E-007). Fases 2 a 5 sin iniciar. La GNN todavía no se ha entrenado: no hay ningún resultado sobre las hipótesis H1a ni H1b.

## 1. Éxitos

### Instrumentos (Fase 0)

| Qué | Resultado | Fuente |
|---|---|---|
| Calibración de E95 contra desplazamientos conocidos | pendiente 0.99954, intercepto −9.5 × 10⁻⁸, R² 0.9999997 (45 mediciones) | `metricas/fase0_calibracion_regresion.json` |
| Repetibilidad de E95 en mallas de prueba | CV máximo 0.27 % con 100,000 muestras | `metricas/fase0_repetibilidad_seleccion.json` |
| Repetibilidad de E95 en mallas reales | CV máximo 0.63 % con 100,000 muestras (3 piezas, 10 semillas) | `metricas/fase1_repetibilidad_reales_resumen.csv` |
| Reproducibilidad frente a pymeshlab | diferencia relativa máxima de E95: 0.43 % (15 pares) | `metricas/fase0_reproducibilidad_resumen.json` |
| Remallador de triángulos con campo de tamaño (`remesh_sizing`, CGAL 6.2.1) | 6 de 6 mallas válidas; sigue el campo (aristas de ≈ 0.021 a ≈ 0.060 × diagonal con gradiente) | `metricas/fase0_humo_remesh.csv` |
| PyTorch Geometric en la GPU del equipo (MPS) | GCN, GraphSAGE, GAT y scatter corren sin caer a CPU | `environment.lock` |
| Pruebas unitarias | 30 de 30 pasan | `tests/` |

- La decisión de usar 100,000 muestras (enmienda E-001) quedó respaldada con datos: con 10,000 la E95 media se sesga hasta +1.05 % y con 100,000 menos de 0.25 % (`metricas/fase0_sesgo_n.csv`).

### Datos (Fase 1)

- **Se encontró una fuente con quads de artista.** Poly Haven, Blender Human Base Meshes y la parte de GitHub de Objaverse-XL conservan las caras poligonales, así que el filtro de quads del protocolo se aplica directamente (`metricas/fase1_fuentes_quads_resumen.json`).
- **Conjunto final: 569 piezas de una sola malla**, con mediana de ≈ 1,800 caras y 98 % de quads en promedio; 532 son cerradas (`grupos/identidad.csv`).
- **Particiones sin fuga:** 397 / 86 / 86 piezas en 86 / 20 / 20 grupos de identidad; ningún grupo aparece en dos particiones (`metricas/fase1_particiones_resumen.json`).
- **Malla densa fiel:** la E95 entre la malla densa (subdivisión + vóxeles) y la del artista tiene mediana 0.0011 y máximo 0.0157 en las piezas usables (`grupos/piezas_densas.csv`).
- **Procedencia completa:** licencia, autor, URL y SHA-256 de cada original; los 2,865 archivos descargados de Objaverse-XL coinciden con el hash de sus anotaciones (`grupos/xl_descargas.csv`).
- **Descarga eficiente:** bastó una tanda de 3,000 archivos (2.3 GB) para superar la meta de 500 piezas.

### Quads (exploración)

- **Gmsh genera quads que siguen el mapa de densidad.** En la esfera de prueba: 1,780 quads, cero triángulos, aristas de 0.054 a 0.196 según el campo, en 0.3 s.
- **En las piezas reales donde funciona, el resultado es limpio:** 99.1 a 99.96 % de quads, una componente, cero aristas no manifold, E95 contra la densa de 0.0008 a 0.0103, 1 a 4 s por corrida (`metricas/explora_quads_gmsh.csv`).

## 2. Problemas

### Problemas que cambiaron el diseño

| Problema | Evidencia | Consecuencia |
|---|---|---|
| Los GLB de Objaverse 1.0 solo contienen triángulos | 100 % de las caras del lote de 50 (`metricas/fase1_lote50_resumen.json`) | El filtro "quads > 0.8" del protocolo no se podía aplicar; se abandonó Objaverse 1.0/++ (E-006) |
| Casi ninguna malla tiene una sola componente | 8 de 50 en el lote; mediana de 13 componentes | Primero "componente principal" (E-004), después "cada pieza es una unidad" (E-007) |
| El sustituto de quads ("tris to quads" de Blender) no distingue topología de artista | AUC 0.644 frente al criterio de 0.90; una malla isotrópica obtiene 65–91 % de quads (`metricas/fase1_calibracion_proxy_resumen.json`) | E-005 no adoptada; ese porcentaje tampoco sirve como medida de calidad de quads |
| El remallador del protocolo produce triángulos y el objetivo es quads | Limitación ya prevista en el protocolo | Exploración de un remallador de quads (E-008, sin adoptar) |
| El remallador de quads falla en la mitad de las piezas reales | 4 de 8 piezas: 3 por parametrización, 1 por recombinación (`metricas/explora_quads_gmsh.csv`) | Decisión pendiente; si se acepta, val y test bajarían a unas 40–45 piezas |

### Pérdidas de datos en el camino

- **Piezas abiertas:** 259 de 862 piezas aceptadas se excluyeron porque el remallado por vóxeles las fragmenta; 31 más por E95 alta y 3 por número de triángulos (`grupos/piezas_densas.csv`).
- **Rendimiento bajo de las fuentes:** de 852,668 componentes conexas, 2,434 tienen entre 1,000 y 30,000 caras y 1,037 de ellas superan 80 % de quads.
- **Descargas fallidas:** 130 archivos de Objaverse-XL ya no existen en GitHub (HTTP 404); 12 modelos de Poly Haven y 5 de Objaverse-XL superaron el tope de tamaño.

### Debilidades del conjunto actual

- **Pocos grupos independientes en val y test:** 20 cada uno. La unidad para la estadística es el grupo, no la pieza.
- **Un grupo de 229 piezas:** los autores de Poly Haven comparten créditos y quedaron encadenados; cayó completo en train.
- **Casi-duplicados posiblemente sobreestimados:** el criterio marca 269 de 569 piezas.
- **Sin anotaciones de calidad:** Objaverse-XL/GitHub no tiene las etiquetas de Objaverse++ (calidad, escena, transparencia).
- **Licencias distintas a las del protocolo:** 230 de 569 piezas son MIT, Apache, BSD o Unlicense, no CC-BY ni CC0.
- **Conjunto real vacío:** 0 de los 10–12 pares propios (`referencias/reales/metadatos.yaml`).
- **Calibración del proxy solo con sintéticas:** el grupo positivo de E-005 no incluyó mallas quad reales.

### Incidentes técnicos (resueltos)

| Incidente | Solución |
|---|---|
| `remesh_sizing` no compiló al primer intento (CGAL copia el campo de tamaño) | árbol de búsqueda en puntero compartido |
| `objaverse` con varios procesos escribió 50 archivos en `~/.objaverse` | se movieron al proyecto y se sustituyó por un descargador propio |
| Blender cargaba complementos del usuario (daz, mhx, auto-rig) y llenaba los logs de errores | Blender con ajustes de fábrica desde la calibración del proxy |
| La reparación de vértices no manifold no convergía en una pasada | se repite hasta converger |
| Las caras duplicadas inflaban el área de su componente | se limpian antes de medir |
| La URL de Human Base Meshes devolvió una página web | se usó `download.blender.org` |
| Gmsh se cuelga con varios hilos (≈ 20 min perdidos) | un solo hilo y límite de tiempo por corrida |
| Dos scripts de reporte fallaron a medias | se anexó solo lo faltante; quedó anotado en la bitácora |

## 3. Desviaciones del protocolo (enmiendas)

| Enmienda | Qué cambia | Estado |
|---|---|---|
| E-001 | 100,000 muestras para E95 en lugar del mínimo (10,000) | adoptada |
| E-002 | reportes en `reportes/` | adoptada |
| E-003 | excluir el estilo "scanned" | adoptada; sin efecto tras E-006 |
| E-004 | componente principal en lugar de una sola componente | sustituida por E-007 |
| E-005 | sustituto de quads por "tris to quads" | no adoptada (no pasó la calibración) |
| E-006 | fuentes con quads conservados en lugar de Objaverse 1.0/++ | aprobada para pruebas |
| E-007 | la unidad es la pieza (componente conexa) | adoptada |
| E-008 | remallador de quads (Gmsh) en lugar de triángulos | exploración; sin adoptar |

Partes del plan que no se ejecutaron: el segundo lote de 50 de Objaverse++ (perdió sentido con E-006) y las fases 2 a 5.

## 4. Decisiones abiertas

1. Remallador de quads: aceptar la tasa de fallo de Gmsh, invertir en robustez o probar otro.
2. Métrica de calidad de quads para la Etapa B (el porcentaje de quads no sirve).
3. Ampliar la descarga de Objaverse-XL para tener más grupos en val y test.
4. Recuperar o no las piezas abiertas.
5. Confirmar con los directores las licencias permisivas de GitHub.
6. Pares propios para el conjunto real.

---

## Actualización del 2026-10-08: QuadriFlow modificado

Añadida después del balance anterior; no lo sustituye. Fuente: `metricas/explora_quads_quadriflow.csv` y la bitácora de `reportes/reporte_datos.md`.

### Éxito

Se modificó el código de QuadriFlow (el remallador de quads que usa Blender) para que reciba un mapa de escala por vértice (`terceros/LEEME.md`, `terceros/quadriflow_piloto.patch`). En las mismas 8 piezas reales donde Gmsh falló en 4:

| Medida (presupuesto de 5,000 quads) | QuadriFlow modificado | Gmsh |
|---|---|---|
| Corridas que terminan | 24 de 24 (8 piezas × 3 modos) | 8 de 16 |
| Proporción de quads | 100 % | 99.1–99.96 % |
| Una componente, sin aristas no manifold | 24 de 24 | 8 de 8 de las que terminan |
| E95 contra la malla densa | 0.0001–0.0050 | 0.0008–0.0103 |
| Vértices regulares (valencia 4) | 96.9–99.9 % | no medido |
| Tiempo por corrida | 1.3–12.2 s | 0.9–4.4 s |

- Sin mapa de escala, o con escala 1 en todos los vértices, el resultado es idéntico al de QuadriFlow original (las 8 piezas coinciden en caras, E95 y forma).
- Con un gradiente de escala de 0.5 a 1.5, la arista de la zona gruesa es entre 1.6 y 2.4 veces la de la zona fina en 7 de las 8 piezas.

### Problemas

- **Una pieza no siguió el gradiente:** en `ph_wine_bottles_01__p0017` la razón de aristas fue 0.69 (la zona que debía ser gruesa quedó más fina); sin mapa ya era 0.77.
- **El gradiente se sigue solo en parte:** se pidió una razón de ≈ 2.2 entre zonas y se obtuvo 1.6–2.4. En la esfera de prueba, con un gradiente de 0.4 a 2.0 se obtuvo una razón de 2.0 frente a ≈ 3.1 pedida.
- **El presupuesto se desvía con el mapa:** el error de caras va de −37 % a +73 % con gradiente (sin mapa, de −12 % a +35 %). Falta la calibración por bisección.
- **Los quads se alargan:** el percentil 95 de la relación de aspecto sube con el gradiente en 5 de 8 piezas (hasta 2.5).
- **Primer intento sin efecto:** la escala no cambiaba nada hasta activar también el mapa entero (`ComputeIndexMap`), que el programa original siempre calcula con escala uniforme.

---

## Actualización del 2026-10-08 (2): Fase 2 y posible cambio de métrica

Fuente: `reportes/fase2_reporte.md` y `metricas/fase2_val_contrastes_e95.csv`. Todo medido en val; test no se ha tocado.

### Éxitos

- QuadriFlow modificado adoptado como remallador (E-008): 763 de 765 corridas terminan, 100 % de quads, 98–99.6 % de vértices regulares.
- Etiquetas ORÁCULO y mapas UNI y CURV generados para 561 de 569 piezas; el verificador acepta el 100 % en val y test.
- CURV reduce la E95 entre 25 y 32 % respecto a UNI, de forma consistente entre grupos.

### Problemas

- **El ORÁCULO da más E95 que CURV** (entre 23 y 45 % más, mediana por grupo; p = 0.014, 0.049 y < 0.001) y no se distingue de UNI.
- El remallador traduce el mapa solo en parte (pendiente log-log 0.69–0.78).
- 15–27 % de las corridas con mapa no llegan a ±5 % del presupuesto; 46 de 763 mallas no son válidas; las cáscaras delgadas salen con artefactos.

### Posibilidad abierta: cambiar la métrica principal de la Etapa B

Decisión de Iván (2026-10-08): continuar con el protocolo tal cual y dejar el cambio de métrica como posibilidad.

- **Motivo:** el criterio "mejora del ORÁCULO sobre CURV en E95 ≥ 10 %" y el indicador "fracción del techo" suponen que la densidad del artista reduce el error geométrico. En val ocurre lo contrario, así que con E95 el "techo" queda por debajo de la línea base.
- **Alternativa considerada:** medir qué tan parecida es la densidad de la malla resultante a la del artista (por ejemplo, correlación de rangos o error entre la densidad obtenida y la etiqueta), o una métrica funcional de deformación (Edef), en lugar de o además de la E95.
- **Condición:** si se adopta, debe fijarse como enmienda antes de abrir `test_proxy`.
- **Lo que no depende de esto:** la hipótesis H1a (la GNN predice la densidad del artista mejor que la curvatura) se evalúa con correlación de rangos contra la etiqueta, no con E95.

---

## Actualización del 2026-10-09: Fase 3 (Etapa A, GNN aislada)

Fuente: `reportes/fase3_reporte.md`, `metricas/fase3_resumen_arquitectura.csv`, `metricas/fase3_estadistica.json`. Medido en val; test no se ha tocado.

### Éxitos

- Las 36 corridas terminaron sin fallos (16 de búsqueda y 20 finales).
- Usar las aristas aporta: ρ en val de 0.582 (GAT), 0.569 (GraphSAGE) y 0.529 (GCN) frente a 0.416 de la MLP; las seis comparaciones de Tukey son significativas y los supuestos del ANOVA se cumplen (Shapiro p = 0.73; Levene p = 0.40).
- 100 % de los mapas predichos pasan el verificador (criterio: menos de 10 % de rechazo).
- El entrenamiento más largo tomó 39.6 minutos (criterio: menos de 2 horas).
- Modelo congelado: GAT, semilla 3, ρ = 0.584 en val.

### Problemas

- **La ventaja sobre la curvatura es de 0.040, no de 0.10.** CURV alcanza ρ = 0.541; el criterio prefijado "ρ_GNN − ρ_CURV ≥ 0.10" no se cumple en val.
- **Por grupos, la GNN no se distingue de CURV:** la supera en 47 % de los 19 grupos de val (Wilcoxon p = 0.57).
- GCN queda por debajo de CURV (0.529 frente a 0.541).
- La GPU del equipo (MPS) resultó más lenta que la CPU para las redes de grafos (1.5 a 2.4 veces); se entrenó en CPU.
- El mejor ajuste de las cuatro arquitecturas cayó en el borde de la rejilla de búsqueda.
- La variación entre semillas es mínima (s de 0.001 a 0.005), así que el ANOVA detecta diferencias muy pequeñas; esa variación mide el ruido del entrenamiento, no la variación entre piezas.
