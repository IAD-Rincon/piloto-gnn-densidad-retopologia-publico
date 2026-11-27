# Fase 2 (validación): revisión del experimento, correcciones y repetición (v2)

Fecha: 2026-11-25. Partición: solo validación (85 piezas, 19 grupos de identidad). `particiones/test_proxy.csv` no se abrió.
Nada de la corrida original se sobrescribió: todo lo nuevo lleva el sufijo `_v2`.

## 1. Resumen

- La conclusión principal se sostiene y queda mejor respaldada: **el mapa de curvatura (CURV) da menos error que el uniforme (UNI)** a 5,000 y 10,000 caras, y **el mapa del artista (ORÁCULO) da más error que CURV** a 10,000 caras. ORÁCULO y UNI no se distinguen en ningún presupuesto.
- Los cocientes cambiaron de tamaño: ORÁCULO/CURV a 10,000 caras baja de 1.45 a **1.32**, y CURV/UNI a 10,000 baja de 0.73 a **0.64**. La cifra original de 1.45 estaba inflada por depender de una sola semilla del remallador.
- A 2,000 y 5,000 caras, ORÁCULO/CURV queda en el límite: el cociente es estable (1.18 a 1.34 según el análisis), pero pasa o no pasa la corrección de Holm según la regla elegida. No debe reportarse como significativo sin esa advertencia.
- Hallazgo nuevo, que la corrida original no podía ver: **el remallador produce a veces mallas "válidas" con un error varias veces mayor que el de otra semilla de la misma condición** (151 de 2,135 corridas válidas con repetición, 7.1 %). Son mallas cerradas y manifold que dejan zonas del original sin cubrir. El verificador de validez no las detecta.
- El ruido del remallador no es despreciable: con una sola semilla, entre 18 % y 37 % de las piezas cambia el signo de su cociente al cambiar de semilla.

## 2. Fallos y sesgos encontrados en el experimento original

| # | Problema | Efecto | Estado |
|---|---|---|---|
| 1 | Una sola semilla del remallador por condición | El ruido del remallador nunca se estimó; cada cociente por pieza mezclaba efecto del mapa y azar | Corregido: 3 semillas |
| 2 | La calibración del presupuesto se atascaba | 15.2 % de las corridas terminadas fuera de ±5 %, y más en los mapas no uniformes (CURV 21.7 %, ORÁCULO 17.6 %, UNI 6.3 %): los mapas no se comparaban con el mismo número de caras | Corregido: calibrador nuevo; queda 7.9 % fuera |
| 3 | El análisis principal incluía mallas no válidas | E95 medida sobre mallas rotas (46 de 763) | Corregido: el principal usa solo válidas |
| 4 | Nueve contrastes sin corrección por multiplicidad | Dos de los tres p de ORÁCULO/CURV no sobrevivían a Holm | Corregido: Holm sobre los nueve en cada análisis |
| 5 | El texto del reporte decía "pares" y el CSV usaba tríos | Cifras no reproducibles desde la descripción | Corregido: regla única (tríos), escrita en el script |
| 6 | Mallas válidas con error anómalo | Invisible con una semilla; contamina la media | Detectado en v2; tratado con tres análisis post hoc |
| 7 | 10 de 19 grupos tienen una sola pieza y un grupo tiene 32 | La mediana por grupo pesa igual a un grupo de 1 pieza que a uno de 32 | No corregible sin más datos |
| 8 | `valida` no revisa autointersecciones ni cobertura | Ver punto 6 | No corregido; queda como pendiente |

Se revisaron y se descartaron como fuente de sesgo: el piso de E95 de la malla del grafo (mediana de 1 % a 8 % de la E95 medida), el muestreo de la medición (coeficiente de variación menor a 1 %) y el signo del error de presupuesto (no difiere de forma sistemática entre mapas).

## 3. Cambios hechos

1. **Semillas.** Cada pieza × mapa × presupuesto se remalla con las semillas 0, 1 y 2 de QuadriFlow (`-seed`): 85 × 3 × 3 × 3 = 2,295 corridas, frente a 765.
2. **Calibrador nuevo** (`calibrar_presupuesto_v2` en `src/piloto/tamano.py`; el original no se tocó). Interpola en log-log cuando el objetivo queda entre dos intentos, usa secante con pendiente acotada cuando no, nunca repite un pedido ya probado y no aborta si un intento falla. Máximo 8 iteraciones.
3. **Unidad de análisis.** Por pieza × mapa × presupuesto se toma la media del log E95 sobre las semillas usables. El resto no cambia: log-cociente por pieza, mediana por grupo, Wilcoxon exacto bilateral, Holm sobre los nueve contrastes.
4. **Análisis principal con solo mallas válidas** y emparejamiento por tríos (los tres mapas con al menos una semilla válida).
5. **Sensibilidades fijadas antes de ver los resultados:** (a) todas las terminadas; (b) válidas y dentro de ±5 %; (c) E95 ajustada al presupuesto exacto, E95 · (caras / presupuesto); (d) solo semilla 0.
6. **Sensibilidades añadidas después de ver los resultados (post hoc, marcadas con \*):** (e) mediana de semillas; (f) mejor semilla; (g) principal sin corridas anómalas, definidas como E95 mayor a 3 veces la mínima entre las semillas válidas de la misma condición. Se añadieron por el hallazgo del punto 6 de la tabla anterior; el umbral de 3 se eligió a posteriori.

## 4. Resultados

### 4.1 Ejecución

| | Original | v2 |
|---|---:|---:|
| Corridas | 765 | 2,295 |
| Terminadas | 763 | 2,290 |
| Fallos | 2 | 5 (todos "coordenadas no finitas" en la salida de QuadriFlow) |
| Mallas no válidas | 46 (6.0 %) | 140 (6.1 %) |
| Terminadas dentro de ±5 % | 84.8 % | 92.1 % |
| Dentro de ±5 % por mapa (UNI / CURV / ORÁCULO) | 93.7 / 78.3 / 82.4 % | 96.5 / 89.8 / 90.1 % |
| Tiempo de pared | 2,645 s (12 procesos) | 8,757 s (14 procesos) |

La diferencia de cumplimiento entre mapas se redujo de 15 a 7 puntos, pero no desapareció: UNI sigue calibrando mejor.

### 4.2 Contrastes: original frente a v2

Cociente = mediana por grupo de E95(a) / E95(b). Menor que 1 significa que el primer mapa tiene menos error.

**Solo mallas válidas** (original: una semilla; v2: análisis principal, media de tres semillas):

| Contraste | Caras | Original: cociente | grupos | p | p Holm | v2: cociente | grupos | p | p Holm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| CURV/UNI | 2,000 | 0.78 | 16 | 0.0076 | 0.0458 | 0.75 | 18 | 0.0539 | 0.2154 |
| CURV/UNI | 5,000 | 0.67 | 18 | 1.5e-05 | 1.4e-04 | 0.68 | 18 | 1.9e-04 | 0.0013 |
| CURV/UNI | 10,000 | 0.73 | 16 | 6.1e-05 | 4.9e-04 | 0.64 | 19 | 3.8e-06 | 3.4e-05 |
| ORÁCULO/CURV | 2,000 | 1.33 | 16 | 0.0739 | 0.2957 | 1.18 | 18 | 0.0066 | 0.0395 |
| ORÁCULO/CURV | 5,000 | 1.24 | 18 | 0.0208 | 0.1041 | 1.29 | 18 | 0.0120 | 0.0602 |
| ORÁCULO/CURV | 10,000 | 1.45 | 16 | 6.1e-05 | 4.9e-04 | 1.32 | 19 | 7.6e-06 | 6.1e-05 |
| ORÁCULO/UNI | 2,000 | 0.91 | 16 | 0.7057 | 1.0000 | 1.00 | 18 | 0.8986 | 0.8986 |
| ORÁCULO/UNI | 5,000 | 0.96 | 18 | 0.2837 | 0.8512 | 0.95 | 18 | 0.3038 | 0.6076 |
| ORÁCULO/UNI | 10,000 | 0.99 | 16 | 0.7820 | 1.0000 | 0.96 | 19 | 0.1819 | 0.5456 |

**Todas las terminadas** (original: análisis publicado; v2: sensibilidad a):

| Contraste | Caras | Original: cociente | grupos | p | p Holm | v2: cociente | grupos | p | p Holm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| CURV/UNI | 2,000 | 0.75 | 19 | 0.0046 | 0.0275 | 0.74 | 19 | 0.0095 | 0.0473 |
| CURV/UNI | 5,000 | 0.68 | 19 | 9.7e-04 | 0.0068 | 0.72 | 19 | 1.3e-04 | 8.8e-04 |
| CURV/UNI | 10,000 | 0.73 | 19 | 3.8e-06 | 3.4e-05 | 0.64 | 19 | 3.8e-06 | 3.4e-05 |
| ORÁCULO/CURV | 2,000 | 1.27 | 19 | 0.0141 | 0.0703 | 1.19 | 19 | 0.0124 | 0.0494 |
| ORÁCULO/CURV | 5,000 | 1.23 | 19 | 0.0494 | 0.1975 | 1.30 | 19 | 0.0062 | 0.0371 |
| ORÁCULO/CURV | 10,000 | 1.45 | 19 | 7.6e-06 | 6.1e-05 | 1.33 | 19 | 3.8e-05 | 3.1e-04 |
| ORÁCULO/UNI | 2,000 | 0.89 | 19 | 0.5678 | 0.9962 | 1.03 | 19 | 0.9217 | 0.9217 |
| ORÁCULO/UNI | 5,000 | 0.95 | 19 | 0.3321 | 0.9962 | 0.97 | 19 | 0.3525 | 0.7049 |
| ORÁCULO/UNI | 10,000 | 0.97 | 19 | 0.3525 | 0.9962 | 0.93 | 19 | 0.2253 | 0.6760 |

### 4.3 Sensibilidades de v2

Cada celda: cociente mediano por grupo (p de Holm sobre los nueve contrastes de ese análisis). Las columnas con \* son post hoc.

| Contraste | Caras | Principal | a | b | c | d | e* | f* | g* |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| CURV/UNI | 2,000 | 0.75 (0.2154) | 0.74 (0.0473) | 0.76 (0.0947) | 0.74 (0.2661) | 0.74 (0.1677) | 0.76 (0.1931) | 0.73 (0.0285) | 0.74 (0.0202) |
| CURV/UNI | 5,000 | 0.68 (0.0013) | 0.72 (8.8e-04) | 0.68 (0.0013) | 0.69 (0.0010) | 0.69 (0.0031) | 0.68 (0.0015) | 0.69 (0.0047) | 0.69 (0.0015) |
| CURV/UNI | 10,000 | 0.64 (3.4e-05) | 0.64 (3.4e-05) | 0.60 (3.4e-05) | 0.66 (3.4e-05) | 0.70 (0.0014) | 0.63 (3.4e-05) | 0.66 (3.4e-05) | 0.64 (3.4e-05) |
| ORÁCULO/CURV | 2,000 | 1.18 (0.0395) | 1.19 (0.0494) | 1.20 (0.0395) | 1.20 (0.0395) | 1.29 (0.0786) | 1.22 (0.1518) | 1.27 (0.0602) | 1.24 (0.0202) |
| ORÁCULO/CURV | 5,000 | 1.29 (0.0602) | 1.30 (0.0371) | 1.29 (0.0602) | 1.31 (0.0602) | 1.29 (0.1677) | 1.30 (0.0538) | 1.30 (0.0637) | 1.34 (0.0481) |
| ORÁCULO/CURV | 10,000 | 1.32 (6.1e-05) | 1.33 (3.1e-04) | 1.35 (6.1e-05) | 1.33 (2.1e-04) | 1.33 (0.0440) | 1.34 (0.0099) | 1.36 (0.0010) | 1.32 (0.0055) |
| ORÁCULO/UNI | 2,000 | 1.00 (0.8986) | 1.03 (0.9217) | 0.99 (0.7337) | 1.00 (0.9661) | 0.92 (1.0000) | 0.96 (0.8986) | 1.00 (0.7987) | 1.03 (0.9323) |
| ORÁCULO/UNI | 5,000 | 0.95 (0.6076) | 0.97 (0.7049) | 0.95 (0.5675) | 0.95 (0.6931) | 0.93 (1.0000) | 0.93 (0.6495) | 0.94 (0.4009) | 0.95 (0.6076) |
| ORÁCULO/UNI | 10,000 | 0.96 (0.5456) | 0.93 (0.6760) | 0.94 (0.5064) | 0.97 (0.4341) | 0.95 (1.0000) | 0.96 (0.2865) | 0.96 (0.4009) | 0.96 (0.3696) |

Lectura:

- **CURV/UNI a 5,000 y 10,000 caras:** significativo en los ocho análisis; a 10,000 los 19 grupos van en la misma dirección.
- **CURV/UNI a 2,000 caras:** cociente estable (0.73 a 0.76), pero Holm va de 0.020 a 0.27. No concluyente.
- **ORÁCULO/CURV a 10,000 caras:** significativo en los ocho análisis, cociente de 1.32 a 1.36.
- **ORÁCULO/CURV a 2,000 y 5,000 caras:** cociente de 1.18 a 1.34; Holm de 0.020 a 0.17. En el límite.
- **ORÁCULO/UNI:** ningún análisis encuentra diferencia (cocientes de 0.92 a 1.03).
- El análisis d (una sola semilla, como el original, pero con el calibrador nuevo) pierde grupos (16 o 17) y potencia. Eso muestra cuánto dependía el original de la semilla.

### 4.4 Descriptiva por mapa y presupuesto (v2)

E95 en unidades de la diagonal de la caja de la pieza; por pieza se promedia el log E95 de las semillas válidas.

| Mapa | Caras | Corridas | Terminadas | No válidas | Anómalas | Dentro de ±5 % (original → v2) | Iteraciones medias | E95 mediana por pieza | Q25 | Q75 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| UNI | 2,000 | 255 | 254 | 18 | 11 | 91.8 % → 93.7 % | 2.95 | 0.003268 | 0.002295 | 0.006585 |
| UNI | 5,000 | 255 | 255 | 18 | 16 | 95.2 % → 98.8 % | 2.20 | 0.001282 | 0.000894 | 0.002863 |
| UNI | 10,000 | 255 | 254 | 11 | 14 | 94.1 % → 96.9 % | 2.54 | 0.000723 | 0.000443 | 0.001459 |
| CURV | 2,000 | 255 | 254 | 20 | 25 | 72.9 % → 90.9 % | 3.84 | 0.001933 | 0.001342 | 0.004954 |
| CURV | 5,000 | 255 | 255 | 11 | 21 | 83.3 % → 91.4 % | 3.49 | 0.000905 | 0.000620 | 0.001557 |
| CURV | 10,000 | 255 | 254 | 11 | 14 | 78.8 % → 87.0 % | 3.73 | 0.000410 | 0.000297 | 0.000786 |
| ORÁCULO | 2,000 | 255 | 255 | 27 | 16 | 84.7 % → 91.0 % | 3.68 | 0.003714 | 0.001734 | 0.006998 |
| ORÁCULO | 5,000 | 255 | 254 | 12 | 17 | 81.2 % → 88.2 % | 3.75 | 0.001487 | 0.000735 | 0.002872 |
| ORÁCULO | 10,000 | 255 | 255 | 12 | 17 | 81.2 % → 91.0 % | 3.33 | 0.000738 | 0.000376 | 0.001190 |

### 4.5 Ruido del remallador entre semillas

Desviación estándar (DE) del log E95 entre semillas de la misma pieza × mapa × presupuesto (mallas válidas, al menos dos semillas). Una DE de 0.10 equivale a cerca de 10 % de variación.

| Mapa | Caras | Condiciones | DE del log E95 entre semillas (mediana) | Percentil 90 | Mediana sin anómalas |
|---|---:|---:|---:|---:|---:|
| UNI | 2,000 | 79 | 0.093 | 0.65 | 0.093 |
| UNI | 5,000 | 80 | 0.075 | 0.93 | 0.069 |
| UNI | 10,000 | 83 | 0.064 | 0.74 | 0.061 |
| CURV | 2,000 | 79 | 0.116 | 1.04 | 0.095 |
| CURV | 5,000 | 83 | 0.119 | 1.10 | 0.094 |
| CURV | 10,000 | 83 | 0.097 | 1.09 | 0.091 |
| ORÁCULO | 2,000 | 77 | 0.137 | 0.68 | 0.113 |
| ORÁCULO | 5,000 | 81 | 0.137 | 0.79 | 0.091 |
| ORÁCULO | 10,000 | 83 | 0.108 | 1.02 | 0.089 |

La mediana es moderada (6 % a 14 %), pero el percentil 90 llega a factores de 2 a 3: la distribución tiene cola pesada por las corridas anómalas.

Ruido del cociente por pieza si se usara una sola semilla:

| Contraste | Caras | Piezas | DE entre semillas del log-cociente (mediana) | DE entre piezas | Piezas cuyo signo cambia según la semilla |
|---|---:|---:|---:|---:|---:|
| CURV/UNI | 2,000 | 77 | 0.187 | 0.73 | 35 % |
| CURV/UNI | 5,000 | 80 | 0.134 | 0.66 | 30 % |
| CURV/UNI | 10,000 | 82 | 0.100 | 0.73 | 18 % |
| ORÁCULO/CURV | 2,000 | 75 | 0.183 | 0.75 | 33 % |
| ORÁCULO/CURV | 5,000 | 80 | 0.205 | 0.71 | 26 % |
| ORÁCULO/CURV | 10,000 | 80 | 0.144 | 0.97 | 26 % |
| ORÁCULO/UNI | 2,000 | 76 | 0.190 | 0.77 | 36 % |
| ORÁCULO/UNI | 5,000 | 79 | 0.189 | 0.72 | 37 % |
| ORÁCULO/UNI | 10,000 | 80 | 0.122 | 1.15 | 29 % |

### 4.6 Corridas anómalas

- 151 de 2,135 corridas válidas con al menos otra semilla válida (2,150 válidas en total) tienen E95 mayor a 3 veces la mejor semilla de su condición; 34 de 84 piezas tienen al menos una.
- Por mapa (porcentaje de corridas válidas): UNI 4.7 a 6.8 %, CURV 5.8 a 10.7 %, ORÁCULO 7.0 %. No hay un mapa claramente más afectado, salvo CURV a 2,000 caras.
- En esas corridas el error va en un solo sentido: la distancia del original a la malla nueva es en mediana 9.9 veces la inversa. La malla nueva deja zonas del original sin cubrir.
- Todas tienen una sola componente y casi ninguna tiene bordes abiertos, así que pasan el verificador. El error de presupuesto es similar al del resto (3.0 % frente a 2.7 %).
- No dependen de la semilla en particular (50, 45 y 56 casos en las semillas 0, 1 y 2).
- En la corrida original también estaban, sin poder identificarse: entre 4 % y 19 % de las mallas válidas tenían E95 mayor al 1 % de la diagonal.

## 5. Limitaciones que siguen abiertas

- Las sensibilidades e, f y g y el umbral de 3 son post hoc. El análisis principal preespecificado usa la media, que es sensible a las corridas anómalas; aun así coincide con los post hoc en las conclusiones a 10,000 caras.
- Tres semillas estiman mal la cola: no se sabe con precisión la tasa real de corridas anómalas por mapa.
- La estructura de grupos no cambió (10 grupos de una pieza, uno de 32).
- 7.9 % de las corridas siguen fuera de ±5 %, más en CURV y ORÁCULO que en UNI. Las sensibilidades b y c indican que esto no mueve las conclusiones.
- No se inspeccionaron visualmente las mallas anómalas; la explicación de "zonas sin cubrir" viene de la asimetría de las distancias, no de un render.
- Todo es validación. Nada de esto se ha confirmado en `test_proxy`.

## 6. Qué citar en adelante

- CURV/UNI: 0.75 (2,000; no concluyente), 0.68 (5,000; p Holm 0.0013), 0.64 (10,000; p Holm 3.4 × 10⁻⁵).
- ORÁCULO/CURV: 1.18 (2,000; p Holm 0.039, en el límite), 1.29 (5,000; p Holm 0.060), 1.32 (10,000; p Holm 6.1 × 10⁻⁵).
- ORÁCULO/UNI: 1.00, 0.95, 0.96; sin diferencia.
- La cifra 1.45 de la corrida original no debe citarse como estimación del efecto.
- Figura de v2: `analisis/figuras/fase2_mediana_oraculo_curv_10k_v2.png`, pieza `ph_fire_hydrant__p0044`, semilla 2, 10,000 caras. E95: UNI 0.000920, CURV 0.000576, ORÁCULO 0.000762; cociente ORÁCULO/CURV 1.32 en esa semilla y 1.30 en la media de tres semillas (mediana por grupo 1.32). Se eligió entre las 48 piezas con las tres semillas válidas y no anómalas en los tres mapas. La figura anterior (`fase2_mediana_oraculo_curv_10k.png`, pieza `xl_60fa4aa572f1ec49__p0008`) corresponde al cociente 1.45 de la corrida original y ya no debe usarse.

## 7. Rutas de archivos para el otro chat

Raíz del piloto: `~/Documents/Experimentos Tesis/piloto_gnn`

**Resultados de v2**

| Ruta | Contenido |
|---|---|
| `~/Documents/Experimentos Tesis/piloto_gnn/metricas/fase2_calibracion_val_v2.csv` | Una fila por corrida (2,295): id, mapa, presupuesto, semilla, caras, validez, iteraciones, pedido final, error de presupuesto, E95, p95 en ambos sentidos, Chamfer, historial de calibración, fallo |
| `~/Documents/Experimentos Tesis/piloto_gnn/metricas/fase2_val_v2_contrastes.csv` | Los 9 contrastes × 8 análisis: piezas, grupos, cociente mediano por grupo y por pieza, fracción de grupos a favor, p exacto, p de Holm |
| `~/Documents/Experimentos Tesis/piloto_gnn/metricas/fase2_val_v2_descriptiva.csv` | Por mapa × presupuesto: corridas, terminadas, no válidas, anómalas, % dentro de ±5 %, iteraciones, E95 mediana y cuartiles |
| `~/Documents/Experimentos Tesis/piloto_gnn/metricas/fase2_val_v2_ruido_semilla.csv` | DE del log E95 entre semillas por mapa × presupuesto (mediana, percentil 90, sin anómalas) |
| `~/Documents/Experimentos Tesis/piloto_gnn/metricas/fase2_val_v2_ruido_cociente.csv` | Ruido del cociente por pieza con una semilla y % de piezas que cambian de signo |
| `~/Documents/Experimentos Tesis/piloto_gnn/analisis/figuras/fase2_mediana_oraculo_curv_10k_v2.png` | Figura de tres paneles de v2 (5400 × 2025 px, 300 ppp): pieza `ph_fire_hydrant__p0044`, semilla 2, 10,000 caras |
| `~/Documents/Experimentos Tesis/piloto_gnn/scripts/fase2_render_mediana_v2.py` | Elige la pieza y la semilla y genera esa figura; paneles sueltos en `~/Documents/Experimentos Tesis/piloto_gnn/ejecuciones/fase2_render_mediana_v2/` |
| `~/Documents/Experimentos Tesis/piloto_gnn/salidas/fase2_val_v2/<MAPA>/<presupuesto>/s<semilla>/<id>.obj` | Mallas remalladas de v2 (949 MB); MAPA es UNI, CURV u ORACULO |
| `~/Documents/Experimentos Tesis/piloto_gnn/ejecuciones/fase2_calibracion_val_v2.jsonl` | Registro corrida por corrida, que permite reanudar |
| `~/Documents/Experimentos Tesis/piloto_gnn/ejecuciones/fase2_calibracion_val_v2_log.txt` | Log de avance y tiempos de la corrida |

**Código y configuración de v2**

| Ruta | Contenido |
|---|---|
| `~/Documents/Experimentos Tesis/piloto_gnn/config/fase2_v2.yaml` | Semillas, tolerancia, máximo de iteraciones, calibrador, beta del ajuste por caras, procesos |
| `~/Documents/Experimentos Tesis/piloto_gnn/scripts/fase2_calibracion_val_v2.py` | Lanza las 2,295 corridas; se reanuda solo si se interrumpe |
| `~/Documents/Experimentos Tesis/piloto_gnn/scripts/fase2_analisis_v2.py` | Análisis completo; las reglas y cuáles son post hoc están en el encabezado |
| `~/Documents/Experimentos Tesis/piloto_gnn/src/piloto/tamano.py` | `calibrar_presupuesto_v2` (nuevo) y `calibrar_presupuesto` (original, intacto) |

**Corrida original y análisis previos (sin cambios)**

| Ruta | Contenido |
|---|---|
| `~/Documents/Experimentos Tesis/piloto_gnn/metricas/fase2_calibracion_val.csv` | Las 765 corridas originales |
| `~/Documents/Experimentos Tesis/piloto_gnn/metricas/fase2_val_contrastes_e95.csv` | Contrastes originales, todas las terminadas |
| `~/Documents/Experimentos Tesis/piloto_gnn/metricas/fase2_val_contrastes_e95_sensibilidad.csv` | Contrastes originales, todas y solo válidas |
| `~/Documents/Experimentos Tesis/piloto_gnn/metricas/fase2_val_contrastes_e95_holm.csv` | Contrastes originales con p de Holm |
| `~/Documents/Experimentos Tesis/piloto_gnn/metricas/fase2_val_e95_descriptiva.csv` | Descriptiva original por mapa × presupuesto |
| `~/Documents/Experimentos Tesis/piloto_gnn/scripts/fase2_contrastes_holm.py` | Genera los dos CSV anteriores y comprueba que reproducen los originales |
| `~/Documents/Experimentos Tesis/piloto_gnn/salidas/fase2_val/<MAPA>/<presupuesto>/<id>.obj` | Mallas de la corrida original |
| `~/Documents/Experimentos Tesis/piloto_gnn/analisis/figuras/fase2_mediana_oraculo_curv_10k.png` | Figura de tres paneles de la pieza `xl_60fa4aa572f1ec49__p0008` (corrida original) |
| `~/Documents/Experimentos Tesis/piloto_gnn/scripts/fase2_render_mediana.py` y `~/Documents/Experimentos Tesis/piloto_gnn/src/blender/render_tripanel.py` | Generan esa figura |

**Datos de apoyo y reportes**

| Ruta | Contenido |
|---|---|
| `~/Documents/Experimentos Tesis/piloto_gnn/grupos/identidad.csv` | id, grupo de identidad y partición de cada pieza |
| `~/Documents/Experimentos Tesis/piloto_gnn/metricas/fase2_grafos.csv` | Métricas de la malla del grafo por pieza (piso de E95) |
| `~/Documents/Experimentos Tesis/piloto_gnn/reportes/fase2_repeticion_v2.md` | Este documento |
| `~/Documents/Experimentos Tesis/piloto_gnn/reportes/reporte_datos.md` | Reporte de datos; las entradas de v2 están anexadas al final de las secciones bitácora, fase 2, inventario y pendientes |
| `~/Documents/Experimentos Tesis/piloto_gnn/reportes/fase2_reporte.md` | Reporte original de la Fase 2 |

No abrir: `~/Documents/Experimentos Tesis/piloto_gnn/particiones/test_proxy.csv`.

Para reproducir el análisis: `cd "~/Documents/Experimentos Tesis/piloto_gnn" && .venv/bin/python scripts/fase2_analisis_v2.py`
