# Contexto

Soy Iván Rincón, estudiante de la Maestría en Ciencias e Innovación Tecnológica (UPChiapas). Mi tesis propone un sistema híbrido de retopología 3D: una GNN estima SOLO un mapa de densidad poligonal local (campo escalar finito, no negativo, normalizado al presupuesto) y módulos deterministas hacen el remallado, la proyección y la validación. La GNN nunca genera vértices, caras ni conectividad.

Quiero un **experimento piloto de factibilidad de la GNN** para la materia Técnicas Experimentales. Trabaja en esta carpeta. Equipo: MacBook Pro M4 Max, 128 GB RAM, macOS arm64, Homebrew disponible.

## Reglas generales

- Antes de escribir código, entra en modo plan, propón la estructura y espera mi aprobación.
- Trabaja por fases. **Al terminar cada fase, detente**, resume los resultados y espera mi OK.
- Todo debe ser reproducible: semillas fijas, configuraciones en YAML, versiones registradas (`environment.lock`, `pip freeze`, versión de CGAL y de Blender) y hashes SHA-256 de cada activo original.
- Los originales nunca se modifican. Las salidas intermedias se conservan.
- Usa pytest para las métricas, las etiquetas y la verificación de mapas.
- Nunca ajustes umbrales, métricas ni arquitectura después de ver el conjunto de prueba. Si algo debe cambiar, regístralo en `documentacion/enmiendas.md` con su justificación.
- La unidad independiente es el MODELO 3D. Vértices, caras y muestras son observaciones anidadas; nunca las trates como réplicas.
- Si algo falla o no se puede instalar, dímelo; no inventes resultados ni rellenes datos.

## Estructura de carpetas (de mi protocolo)

```
originales/      activos inmutables + licencias
grupos/          identidad, familia y procedencia de cada activo
derivados/       copias normalizadas y mallas densas generadas
referencias/     mallas del artista (MAN proxy) y mis retopologías reales
particiones/     train / val / test_proxy / test_real (por identidad)
ejecuciones/     configuraciones, semillas, mapas y logs
salidas/         mallas remalladas por método y presupuesto
metricas/        CSV sin interpretar
analisis/        scripts, tablas, figuras y reportes
documentacion/   diccionario de datos, decisiones y enmiendas
src/             código del paquete
tests/
```

## Entorno

- venv con Python 3.11. Paquetes: numpy, scipy, trimesh, pymeshlab, libigl (python), potpourri3d (geodésicas o difusión de calor), torch con MPS, torch_geometric, pandas, statsmodels, pingouin, matplotlib, pyyaml y objaverse.
- PyTorch Geometric puede no soportar todas las operaciones en MPS. Verifica qué funciona y usa CPU si es necesario. Registra el dispositivo usado en cada corrida.
- CGAL desde Homebrew. Compila un pequeño programa de línea de comandos en C++ (CMake) llamado `remesh_sizing`:
  - Entrada: malla `.ply`/`.obj` + archivo con la longitud de arista objetivo por vértice + número de iteraciones.
  - Salida: malla remallada.
  - Usa `isotropic_remeshing` con un campo de tamaño propio (basado en el ejemplo oficial `isotropic_remeshing_with_custom_sizing_example.cpp` de CGAL ≥ 6.0) e interpola el tamaño a partir de los vértices de la malla de entrada.
  - Llámalo desde Python con subprocess.
- Blender sin interfaz (`blender -b --python`) para la remalla por vóxeles y los renders. Detecta la ruta de Blender en mi sistema.

---

# REPORTE DE DATOS (obligatorio en todas las fases)

Además de los entregables de cada fase, mantén un **reporte de datos en Markdown**: `analisis/reporte_datos.md`. NO es el reporte formal ni debe interpretar ni concluir. Es el registro factual y completo que usaré después para escribir el reporte formal y la bitácora de experimentos.

## Reglas

- Actualízalo al terminar cada fase y cada corrida relevante. Agrega contenido; nunca borres ni reescribas entradas anteriores. Si algo se corrige, añade una entrada nueva que diga qué se corrigió, por qué y a qué entrada anterior se refiere.
- Solo hechos y números: qué se hizo, con qué, cuándo, qué salió. Nada de "esto demuestra" ni "esto sugiere".
- Cada cifra debe enlazar a su archivo fuente (ruta relativa al CSV, YAML, log o figura). No copies tablas enormes: pon un resumen y la ruta al CSV completo.
- Marca con `⚠️` toda desviación del plan, fallo, exclusión, reintento, uso de la ruta de respaldo o decisión tomada sobre la marcha.
- Usa fecha y hora local (America/Mexico_City, formato ISO 8601).

## Estructura del archivo

```markdown
# Reporte de datos: Piloto de factibilidad GNN-densidad

## 0. Ficha del entorno
- Equipo, SO, chip, RAM
- Versiones: Python, PyTorch, PyG, CGAL, Blender, trimesh, pymeshlab, libigl, potpourri3d
- Dispositivo de cómputo usado (MPS/CPU) y operaciones que cayeron a CPU
- Commit de git del código en cada fase

## 1. Bitácora cronológica
Una entrada por evento (corrida, descarga, compilación, fallo, decisión):

### [AAAA-MM-DD HH:MM] Fase X: título breve
- **Acción:** qué se ejecutó (comando o script + config YAML)
- **Unidades/tratamientos:** modelos, mapas, presupuestos, arquitecturas, semillas
- **Equipo y calibración:** dispositivo, instrumento/métrica y su versión calibrada
- **Condiciones:** carga del sistema relevante, procesos en paralelo, temperatura si se mide
- **Procedimiento y desviaciones:** ⚠️ cualquier diferencia con el plan
- **Resultados crudos:** números clave + rutas a archivos
- **Fallos y exclusiones:** tipo (entrada, comparador, remallado, mapa rechazado, medición no disponible), conteo, ids afectados y motivo
- **Duración:** tiempo de reloj
- **Operador:** Claude Code (sesión) / Iván

## 2. Datos por fase

### Fase 0: Instrumentos
- Tabla de calibración: d conocido vs E95 medido (todas las réplicas)
- Regresión: pendiente, intercepto, R², error estándar, residuos (ruta a figura)
- Repetibilidad: N muestras × semilla × modelo → E95, media, s, CV, tiempo
- Reproducibilidad: E95 propio vs Hausdorff pymeshlab por par
- N de muestras seleccionado y criterio aplicado

### Fase 1: Datos
- Embudo de filtrado: conteo en cada filtro (inicial → calidad → licencia → topología → final)
- Distribución de licencias, caras, proporción de quads, categorías/figura
- E95 malla densa vs malla del artista (resumen + CSV)
- Grupos de identidad: número de grupos, duplicados detectados
- Particiones: n modelos y n grupos por partición; verificación de no-fuga (resultado)
- Conjunto real: ids registrados y estado

### Fase 2: Etiquetas y mapas
- Parámetros finales: radio, suavizado, normalización, ε de CURV
- Estadísticas de etiquetas por partición (min, p5, mediana, p95, max del log-densidad)
- Calibración del tamaño de arista: iteraciones de bisección, error de presupuesto alcanzado
- Verificador: tasa de aceptación por tipo de mapa y motivos de rechazo
- Rutas a renders de mapas

### Fase 3: Etapa A
- Tabla completa: arquitectura × semilla → ρ_val, MAE_val, % mapas válidos, épocas, tiempo, dispositivo
- Hiperparámetros probados y elegidos (con valor en val)
- ρ de CURV vs etiqueta en val (línea base)
- Salidas estadísticas sin interpretar: tabla ANOVA, Tukey, Levene, normalidad de residuos
- Modelo congelado: ruta, hash de pesos, config

### Fase 4: Etapa B
- Matriz de corridas: modelo × mapa × presupuesto, con orden aleatorio ejecutado y semilla
- Por celda: E95, Chamfer, caras obtenidas, error de presupuesto, validez, forma de cara, tiempo, respaldo usado (sí/no)
- Resumen descriptivo por mapa × presupuesto: media, s, mediana, IQR, n
- Fracción del techo por modelo y presupuesto
- Salidas estadísticas sin interpretar: modelo mixto, Friedman, contrastes con Holm, IC, tamaños de efecto
- test_proxy y test_real en secciones separadas

## 3. Inventario de archivos
Tabla: ruta | tipo | fase | descripción | hash SHA-256

## 4. Pendientes y preguntas abiertas
Decisiones que requieren mi aprobación o la de mis directores (sin resolverlas tú)
```

- Al cerrar cada fase, además de detenerte, dame un resumen de 5 líneas con las entradas nuevas del reporte de datos.
- En la Fase 5, el reporte interpretativo (`reporte_piloto.md`) debe citar el reporte de datos como fuente de cada cifra.

---

# FASE 0. Instrumentos y calibración

1. Implementa en `src/metricas.py`:
   - **E95:** máximo de los percentiles 95 de las distancias punto-superficie en ambas direcciones (muestras de A hacia la superficie de B y de B hacia la de A), normalizado por la diagonal de la caja envolvente del original.
   - **Chamfer simétrica normalizada.**
   - **Cumplimiento de presupuesto:** error relativo del número de caras.
   - **Validez topológica:** aristas no manifold, caras degeneradas, componentes, autointersecciones.
   - **Forma de cara:** cuantiles de la relación de aspecto y del ángulo mínimo.
2. **Calibración:** con 3 mallas de prueba, aplica desplazamientos normales conocidos d ∈ {0, 0.001, 0.002, 0.005, 0.01} × diagonal. Ajusta una regresión lineal de la E95 medida contra d y reporta pendiente, intercepto, R² y residuos. Espero pendiente ≈ 1 e intercepto ≈ 0.
3. **Repetibilidad:** N de muestras ∈ {10k, 50k, 100k, 500k} × 10 semillas × 3 modelos (bloques). Reporta el CV de E95 y el tiempo para cada N. Propón el N mínimo con CV < 1 %.
4. **Reproducibilidad:** compara tu E95 contra el Hausdorff de pymeshlab en los mismos pares.
5. Entrega `analisis/fase0_reporte.md` con tablas y gráficas, y actualiza `analisis/reporte_datos.md`. **Detente.**

---

# FASE 1. Datos

## 1a. Conjunto proxy (Objaverse++)

1. Descarga las anotaciones de Objaverse++ (Hugging Face `cindyxl/ObjaversePlusPlus`) y las de Objaverse 1.0 (paquete `objaverse`). Inspecciona las columnas reales antes de filtrar y muéstramelas.
2. Filtros:
   - calidad alta;
   - sin escena, sin múltiples objetos, sin transparencia;
   - licencia CC-BY o CC0 (registra la licencia y el autor de cada objeto);
   - después de descargar: una sola componente conectada, manifold o reparable sin cambiar la forma, proporción de quads > 0.8 (lee la malla con sus caras poligonales originales; no la triangules al cargar) y entre 1k y 30k caras.
3. Meta: de 500 a 1,500 mallas. Primero baja un lote de 50 para verificar el flujo y muéstrame estadísticas antes de bajar el resto.
4. Por cada malla de artista (que será el "MAN proxy"), genera su malla densa:
   - normaliza la escala (diagonal = 1) y centra;
   - subdivide (Catmull-Clark, 2 niveles);
   - **remalla por vóxeles en Blender** a ~100k–200k triángulos para borrar la conectividad original (prevención de fuga de datos);
   - verifica que la E95 entre la malla densa y la del artista sea pequeña y regístrala.
5. Grupos de identidad: agrupa por uid, autor y casi-duplicados (hash geométrico o descriptor de forma). Particiones por grupo: 70 % train, 15 % val, 15 % test_proxy. Nunca separes un mismo grupo entre particiones.

## 1b. Conjunto real

- Crea `referencias/reales/` con una plantilla `metadatos.yaml` (id, procedencia, licencia, malla densa, retopología manual, tiempo humano). Yo agregaré ahí de 10 a 12 pares propios.
- Este conjunto es solo `test_real`: no se usa para entrenar ni para elegir nada.

Entrega `documentacion/diccionario_datos.md` y estadísticas por partición, y actualiza `analisis/reporte_datos.md`. **Detente.**

---

# FASE 2. Etiquetas y mapas deterministas

1. Para hacer el grafo, simplifica cada malla densa a ~20k vértices con QEM. Las métricas se calculan siempre contra la malla densa completa.
2. **Etiqueta de densidad (ORÁCULO)** por vértice del grafo:
   - proyecta cada vértice al punto más cercano de la malla del artista;
   - densidad local = 1 / área media de las caras del artista en una vecindad de esa cara;
   - suaviza por difusión de calor sobre la superficie (potpourri3d), con radio parametrizable;
   - normaliza para que la densidad integrada sobre la superficie equivalga al presupuesto de caras;
   - guarda el logaritmo de la densidad. Registra radio, suavizado y normalización en la configuración.
3. **Mapas deterministas:**
   - **UNI:** densidad constante.
   - **CURV:** densidad ∝ (ε + |curvatura media| o curvatura máxima absoluta), suavizada y normalizada igual que el oráculo.
4. **Conversión a tamaño:** longitud de arista objetivo h ∝ 1/√densidad, calibrada para que el número de caras resultante quede cerca del presupuesto. Implementa una búsqueda (bisección sobre la escala global) con tolerancia de ±5 %.
5. **Verificador de mapas** (`src/verificacion.py`):
   - rechaza valores no finitos o negativos;
   - revisa límites mínimo y máximo;
   - revisa saltos entre vecinos por encima de un umbral;
   - renormaliza al presupuesto;
   - si un mapa se rechaza, registra el motivo y usa CURV como respaldo.
6. Pruebas unitarias de todo lo anterior. Actualiza `analisis/reporte_datos.md`. **Detente** y muéstrame visualizaciones de 5 modelos (mapas UNI, CURV y ORÁCULO renderizados en Blender).

---

# FASE 3 (Etapa A). Factibilidad de la GNN aislada

- **Diseño:** completamente aleatorizado.
  - Factor: arquitectura ∈ {MLP sin aristas, GCN, GraphSAGE, GAT}.
  - 5 semillas por nivel = 20 corridas. La unidad experimental es la corrida.
- **Características por vértice:** posición normalizada, normal, curvatura media y gaussiana, área local, y log del presupuesto como escalar global agregado a cada vértice. Usa la misma normalización en todas las particiones.
- **Salida:** log de la densidad. Pérdida: MSE sobre el log de la densidad. Antes de comparar con la etiqueta, renormaliza la predicción al presupuesto.
- **Hiperparámetros:** usa la misma búsqueda pequeña y el mismo presupuesto de épocas para todas las arquitecturas. Selecciona solo con val.
- **Métricas en val:** Spearman ρ, MAE del log de la densidad, porcentaje de mapas que pasan el verificador y tiempo de entrenamiento.
- **Línea de referencia:** la Spearman de CURV contra la etiqueta en val.
- **Análisis:** ANOVA de un factor sobre ρ y Tukey HSD; revisa normalidad de residuos y homogeneidad de varianzas (Levene). Reporta tamaños del efecto e intervalos de confianza.
- Congela la mejor arquitectura y sus pesos en `ejecuciones/congelado/`. Actualiza `analisis/reporte_datos.md`. **Detente.**

---

# FASE 4 (Etapa B). Efecto sobre la malla resultante

- **Diseño:** factorial 4 × 3 con medidas repetidas.
  - Factor A, mapa ∈ {UNI, CURV, GNN, ORÁCULO}.
  - Factor B, presupuesto ∈ {2k, 5k, 10k} caras.
  - Bloque: modelo.
  - Se corre en test_proxy y, por separado, en test_real si ya hay pares.
- Todas las condiciones usan el mismo `remesh_sizing`, la misma proyección y la misma validación. Aleatoriza el orden de ejecución y registra los tiempos.
- **Respuestas:**
  - principal: E95 contra la malla densa;
  - secundarias: Chamfer, cumplimiento de presupuesto, validez, forma de cara y tasa de respaldo.
- **Indicador:** fracción del techo capturada = (E95_CURV − E95_GNN) / (E95_CURV − E95_ORÁCULO), por modelo y presupuesto; resúmela con mediana e IQR.
- **Análisis:**
  - modelo mixto: `E95 ~ mapa * presupuesto + (1 | modelo)`;
  - respaldo no paramétrico: Friedman por presupuesto;
  - contrastes planeados GNN–CURV y ORÁCULO–CURV, con corrección de Holm;
  - reporta diferencias estimadas, intervalos de confianza y tamaños del efecto.
- **Gráficas:** líneas pareadas por modelo, gráficas de interacción mapa × presupuesto y renders comparativos de 4 modelos.
- Actualiza `analisis/reporte_datos.md`. **Detente.**

---

# FASE 5. Reporte

Escribe `analisis/reporte_piloto.md` (interpretativo, basado exclusivamente en `analisis/reporte_datos.md`) con:

1. Pregunta, hipótesis (H1a: ρ_GNN > ρ_CURV; H1b: E95_GNN < E95_CURV con el mismo presupuesto) y sus H0.
2. Diseño, tratamientos, número de unidades y aleatorización.
3. Resultados de las fases 0, 3 y 4 con tablas ANOVA.
4. Evaluación contra estos criterios, ya fijados de antemano:

   | Criterio | Umbral |
   |---|---|
   | ρ_GNN − ρ_CURV | ≥ 0.10 |
   | GNN contra MLP | diferencia significativa |
   | Mejora del ORÁCULO sobre CURV en E95 | ≥ 10 % |
   | Fracción del techo capturada | ≥ 30 % |
   | Tasa de rechazo de mapas | < 10 % |
   | Tiempo de entrenamiento por corrida | < 2 h |

5. Limitaciones:
   - las mallas de Objaverse no son retopologías hechas para animar;
   - la E95 no captura la deformación;
   - el remallador produce triángulos, no quads.
6. Recomendación para el protocolo: unidad de predicción, procedimiento de etiquetas, si conviene una métrica confirmatoria funcional (Edef) y tamaño de muestra sugerido según la variabilidad observada.

Empieza mostrándome el plan.
