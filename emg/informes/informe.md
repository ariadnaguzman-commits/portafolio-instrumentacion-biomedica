# Informe de la práctica EMG

- Equipo: G
- Integrantes: Díaz de León, Guzman, Olvera

## Objetivo

La pregunta de la práctica es cómo cambian la amplitud, la envolvente y el contenido frecuencial de la señal EMG
al modificar la separación entre electrodos. Con Vernier y con el sensor analógico más Arduino sólo se obtuvo señal
con una separación centro a centro de 20 mm; al probar otras distancias la señal se perdía, es por eso que no se cuenta
con las separaciones de comparación.

## Método

Se utilizó un Sensor Muscular EMG Analógico de la marca UNIT para obtener las mediciones de electromiografía, sin embargo 
para lograr digitalizar la señal fue necesario aplicar un offset y una atenuación, para ambas se realizó con el uso de 
potenciometros por lo que lamentablemente no tenemos el valor especifico de resistencia utilizada.

El offset se realizó con un divisor de voltaje, era importante hacer que la señal de EMG fuera siempre positiva ya que, al
la ESP32 solo acepta señales entre 0V y 5V, y nuestra señal original iba de los -1.34V hasta los 6.34V a aproximadamente 50Hz.
Para poder digitalizar la señal, fue necesario subir al menos 1.5 V y atenuar lo suficiente para no salir de el rango permitido.

Los electrodos se colocaron en el antebrazo, a 20mm de distancia ya que a mayor distancia la señal era imperceptible. 
La adquisición fue igual para ambos equipos, con el mismo sujeto.

![Colocación de electrodos, separación de 20 mm](../figuras/foto_colocacion_electrodos_d20.jpg)

Para la adquisición en arduino se utilizó una placa ESP32, entrada `A0`, ADC de 10 bits con referencia nominal de 5.0 V; se realizó
un muestreo durante 60 s de tres contracciones y tres reposos.

Se utilizó el equipo EKG de Vernier exportado desde Graphical Analysis, se analizó el canal `Latest: Potential (mV)`,
interpretado como potencial sin filtrado adicional; se utilizó una frecuencia de muestreo 200 Hz (intervalo constante de 5 ms); 
duración 3.0 s; un solo registro de contracción sin reposo ni repetición.


### PhysioNet

 Se analizó la Base *Examples of Electromyograms* 1.0.0 (PhysioNet; https://physionet.org/content/emgdb/1.0.0/.. Registros disponibles: `emg_healthy`,
 `emg_neuropathy` y `emg_myopathy`, medidos con un aguja concéntrica de 25 mm en tibial anterior; según la fuente, dorsiflexión suave
  del pie contra resistencia y después relajación. No están marcados los instantes de reposo y contracción.
  Se comparó la potencia espectral, la frecuencia mediana y la RMS entre músculo sano y músculo con patologías.


## Resultados

Tablas: `resultados/resumen_por_ventana.csv`, `resultados/repeticiones.csv` y `resultados/comparacion/comparacion_completa.csv`.
Las amplitudes de Vernier (mV en el sensor), Arduino (V en `A0`) y PhysioNet (mV con aguja). No hay comparación entre equipos.

| Fuente | Condición / banda | Ventana [s] | RMS | MAV | Frec. media [Hz] | Frec. mediana [Hz] |
|---|---|---|---:|---:|---:|---:|
| Vernier (mV) | contracción, 20–75 Hz | 0–3 | 0.0569 | 0.0435 | 41.6 | 43.0 |
| Arduino (V) | reposo r1, 20–200 Hz | 0.5–5.5 | 0.00534 | 0.00346 | 115.2 | 120.0 |
| Arduino (V) | contracción r1 | 10.1–20.1 | 0.356 | 0.258 | 97.4 | 101.0 |
| Arduino (V) | reposo r2 | 23.3–28.3 | 0.00515 | 0.00332 | 115.3 | 120.0 |
| Arduino (V) | contracción r2 | 30.0–40.0 | 0.302 | 0.234 | 102.7 | 119.0 |
| Arduino (V) | reposo r3 | 41.9–46.9 | 0.00553 | 0.00358 | 114.8 | 120.0 |
| Arduino (V) | contracción r3 | 49.8–59.8 | 0.329 | 0.249 | 98.1 | 105.0 |
| PhysioNet (mV) | aguja, 20–450 Hz | 0–2 | 0.0559 | 0.0341 | 143.9 | 106.0 |
| PhysioNet (mV) | aguja, 20–200 Hz | 0–2 | 0.0472 | 0.0294 | 83.9 | 76.0 |
| PhysioNet (mV) | aguja, 20–75 Hz | 0–2 | 0.0329 | 0.0220 | 47.7 | 48.0 |

Repetibilidad de Arduino entre las tres contracciones a 20 mm:

| Métrica | Media | Desv. estándar | CV |
|---|---:|---:|---:|
| RMS [V] | 0.329 | 0.027 | 8.2 % |
| MAV [V] | 0.247 | 0.012 | 4.8 % |
| Frecuencia media [Hz] | 99.4 | 2.9 | 2.9 % |
| Frecuencia mediana [Hz] | 108.3 | 9.5 | 8.7 % |
| Potencia espectral en banda [V²] | 0.109 | 0.018 | 16.5 % |

Figuras: `figuras/fig01_arduino_d20_registro_completo.png` (registro de 60 s con ventanas y límites del ADC),
`fig02_arduino_d20_psd_reposo_vs_contraccion.png`, `fig03_arduino_d20_contraccion_r1_analisis.png`,
`fig04_vernier_d20_contraccion_analisis.png` y `fig05_physionet_emg_healthy_analisis.png`.

## Calidad de la medición

**Arduino** (`resultados/calidad/arduino_d20_calidad.json`):

Podemos ver que se cumplió el propósito de hacer una señal digitalizable, es decir, ninguna muestra queda por debajo
de 0, todas están por arriba de 1.070V. Por otro lado, la atenuación no fue del todo aceptable ya que 6 muestras casi 
consecutivas en la primer contracción llegan al limite del ADC.


## Discusión

Para Arduino y para Vernier, no hay forma de comparar entre frecuencias y entre distancias de separación entre electrodos,
es evidente que, en Arduino hay diferencia entre la contracción y la relajación, en la relajación obseramos una señal discontinua
esto puede deberse al offset aplicado es decir, tal vez existen señales en reposo que quedan debajo del offset de aproximadamente 1V,
no necesariamente el músculo sino puede ser ruido eléctronico que se está midiendo y provoca discontinuidades, para este 
dispositivo es notoria la diferencia entre contracción y relajación.

Sobre el Vernier, no tenemos mucha información ya que los datos procesados son de una contracción sostenidal, no hay comparación entre
frecuencias, distancias de electrodos y entre contracción y relajación.

Finalmente, los datos evaluados en Physionet, relevan que en músculo sano, la potencia espectral, la potencia mediana y la RMS son mayores 
en comparación a la existencia de una patología, quiere decir que el músculo cuenta con mayores fibras musculares, las cuales conducen
mayor energía a mayor velocidad; esto es lo que se ve reflejado en las métricas.


## Conclusiones

- Con 20 mm de separación se obtuvo actividad con ambos sistemas. En Arduino, la contracción es claramente distinguible
  del reposo y la amplitud RMS se repite entre tres contracciones.
- No se evaluó el efecto de la separación de electrodos pues la señal se perdía a otras distancias.
- El músculo sano tiene mejor rendimiento ante pruebas de contracción respecto a músculo con patologías.

## Trazabilidad

- Entradas locales (no se publican): `datos/crudos/vernier_d20.csv` (Vernier, 3 s, 200 Hz), `datos/crudos/arduino_d20.csv`
  (Arduino, 60 s, 500 Hz) y `datos/physionet/emg_healthy.dat` con su `.hea` (PhysioNet).
- Para reproducir: copiar esos archivos a las carpetas indicadas y ejecutar `python scripts/ejecutar_analisis.py`
  (parámetros en `config/analisis.csv`; comandos exactos en `resultados/comandos_ejecutados.txt`).
- Fuente de datos: Goldberger *et al.*, PhysioBank, PhysioToolkit y PhysioNet (*Circulation* 101(23), 2000), base
  *Examples of Electromyograms* 1.0.0, <https://physionet.org/content/emgdb/1.0.0/>.
