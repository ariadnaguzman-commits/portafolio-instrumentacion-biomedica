# Reporte comparativo ECG

## Equipo

- Integrantes: Ariadna Guzman, Olvera Cruz Itzel, Díaz de León Ávila Ambar / Equipo G
- Fecha: 2026-11-29
- Commit final: bdfd867

## 1. Configuración

| Parámetro | PhysioNet | BIOPAC | Vernier |
|---|---|---|---|
| Registro / sujeto codificado | 16265 (NSRDB) | S01_ECG_BIOPAC (MP150) | S01_ECG_VERNIER (Vernier) |
| Montaje / derivación | Canal 0: ECG1 (ECG1, ECG2) | CH1 Lead I, CH2 Lead II, CH3 Chest, CH40-43 | Derivacion II (I, II, III) |
| Frecuencia de muestreo | 128 Hz (~7.81 ms) | 500 Hz (2 ms) | 200 Hz (5 ms) |
| Unidades | mV | mV | mV |
| Filtros conocidos | No especificados (NSRDB) | Gain 3, Mode 1, lpn35Hz=0, hp=1 | No especificados (EKG mV) |
| Duración analizada | 10 s | 10 s | 5 s (segmento analizado) |

## 2. Intervalos R–R y frecuencia cardíaca

### PhysioNet

| Intervalo | RR (s) | FC (lpm) |
|---|---|---|
| 1 | 0.6016 | 99.74 |
| 2 | 0.6094 | 98.46 |
| 3 | 0.6016 | 99.74 |
| 4 | 0.6172 | 97.22 |
| 5 | 0.6172 | 97.22 |

### BIOPAC

| Intervalo | RR (s) | FC (lpm) |
|---|---|---|
| 1 | 0.772 | 77.72 |
| 2 | 0.750 | 80.00 |
| 3 | 0.768 | 78.13 |
| 4 | 0.752 | 79.79 |
| 5 | 0.768 | 78.13 |

### Vernier

| Intervalo | RR (s) | FC (lpm) |
|---|---|---|
| 1 | 0.770 | 77.92 |
| 2 | 0.760 | 78.95 |
| 3 | 0.725 | 82.76 |
| 4 | 0.730 | 82.19 |
| 5 | 0.670 | 89.55 |

## 3. Resultados

| Parámetro | PhysioNet | BIOPAC | Vernier |
|---|---|---|---|
| RR promedio (s) | 0.609 | 0.762 | 0.731 |
| FC promedio (lpm) | 98.47 | 78.77 | 82.27 |
| Amplitud de R | ~2.77 mV (ECG1) | ~0.85 mV (Lead II) | ~0.79 mV (Deriv. II) |
| Estabilidad de línea basal (1-3) | 3 | 2 | 2 |
| Claridad QRS (1-3) | 3 | 3 | 3 |
| Ruido de alta frecuencia (1-3) | 3 | 2 | 2 |
| Artefactos de movimiento (1-3) | 3 | 2 | 2 |

## 4. Discusión

1. ¿En cuál registro fue más sencillo identificar los QRS? ¿Por qué?
En PhysioNet (16265, ECG1) y BIOPAC (500 Hz, Lead II) la identificacion de los picos R fue especialmente clara: en PhysioNet por su alta amplitud (~2.77 mV) y estabilidad de linea basal, y en BIOPAC por su mayor resolucion temporal (500 Hz, 2 ms), aunque en Vernier (200 Hz, 5 ms) tambien se distinguieron bien los complejos QRS.

2. ¿Son directamente comparables las frecuencias cardíacas de PhysioNet y los voluntarios? Justifique.
No son directamente comparables sin contexto: el registro 16265 de PhysioNet (98.47 lpm en el segmento analizado) proviene de una base de referencia externa/ambulatoria, mientras que BIOPAC (78.77 lpm) y Vernier (82.27 lpm) corresponden a registros experimentales en voluntarios bajo condiciones y ventanas temporales distintas.

3. ¿Son directamente comparables las amplitudes de R? Justifique.
No en valores absolutos (~2.77 mV en PhysioNet ECG1, ~0.85 mV en BIOPAC Lead II y ~0.79 mV en Vernier Derivacion II), ya que dependen de la derivacion o canal seleccionado, la posicion de electrodos, la ganancia y la calibracion/escalamiento de cada sistema.

4. ¿Qué diferencias pueden explicarse por la derivación o colocación de electrodos?
La orientacion del vector de despolarizacion ventricular respecto a cada derivacion o canal (ECG1, Lead II, Derivacion II) modifica la polaridad y amplitud relativa de las ondas, mientras que el contacto piel-electrodo influye en la impedancia y estabilidad basal.

5. ¿Qué diferencias pueden atribuirse a la cadena de adquisición?
La frecuencia de muestreo (128 Hz en PhysioNet, 200 Hz en Vernier y 500 Hz en BIOPAC), la ganancia/etapa analogica y el acondicionamiento o digitalizacion propios de cada instrumento.

6. Antes de aplicar filtrado digital, ¿qué problema intentaría corregir primero en la adquisición?
Asegurar buen contacto y ubicacion correcta de los electrodos, sujecion de cables y reposo/estabilidad del sujeto para minimizar artefactos de movimiento y variaciones de linea basal desde el origen.

## 5. Figuras

Figuras representativas de cada fuente (sin datos identificables):

- **PhysioNet (16265, ECG1, 128 Hz, 10 s):**
  ![PhysioNet 16265](../resultados/fig_physionet_16265.png)

- **BIOPAC (S01_ECG_BIOPAC, Lead II, 500 Hz, 10 s):**
  ![BIOPAC S01_ECG_BIOPAC](../resultados/fig_s01_ecg_biopac.png)

- **Vernier (S01_ECG_VERNIER, Derivacion II, 200 Hz, segmento de 5 s):**
  ![Vernier S01_ECG_VERNIER](../resultados/fig_s01_ecg_vernier.png)

## 6. Conclusión instrumental

Explique brevemente qué aprendió el equipo sobre adquisición, documentación, calidad y comparación de señales ECG.

El equipo aprendio a verificar metadatos clave (frecuencia de muestreo, unidades, derivacion y filtros), calcular intervalos RR y FC de forma reproducible y comparar senales de distinta procedencia reconociendo sus alcances y limitaciones instrumentales, manteniendo la trazabilidad en Git.
