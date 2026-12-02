# Detector óptico LED–LDR: adquisición y evaluación de umbrales

## 1. Descripción del proyecto

Este proyecto implementa un detector con un LED y una fotorresistencia (LDR). El Arduino controla el LED, mide la señal analógica del LDR y envía por puerto serie el estado programado del LED junto con la lectura ADC. La aplicación de escritorio desarrollada permite visualizar la medición, modificar el umbral de decisión y registrar ensayos en archivos CSV.

Además de la adquisición, el repositorio incluye scripts para analizar las lecturas y evaluar el desempeño del detector mediante matrices de confusión, sensibilidad, especificidad y curvas ROC. Se incorpora un nálisis específico de las cuatro adquisiciones experimentales realizadas con distintos umbrales.

La aplicación Qt permite adquirir y guardar ensayos; el análisis de las cuatro adquisiciones se realiza posteriormente con `analizar_cuatro_umbrales.py`. La interfaz no asigna automáticamente las cuatro condiciones experimentales ni ejecuta ese análisis dentro de Qt.

## 2. Objetivos

- Controlar el encendido y apagado del LED desde la computadora.
- Medir la respuesta de la LDR mediante el ADC del Arduino.
- Mostrar la lectura, la referencia del LED y la decisión del detector.
- Registrar ensayos con su referencia experimental, lectura ADC y clasificación según el umbral.
- Evaluar el desempeño del detector y comparar diferentes umbrales sobre las mismas observaciones.
- Examinar la variación de las lecturas entre las cuatro adquisiciones experimentales.

## 3. Estructura del repositorio

```text
Detector-LDR-Arduino-Qt/
├── README.md
├── ldr.ui
├── ui_ldr.py
├── app_ldr.py
├── analizar_ldr_roc.py
├── analizar_cuatro_umbrales.py
├── comparar_diseno_ldr.py
├── ldr_arduino/
│   └── ldr_arduino.ino
├── datos/
│   ├── ensayos_ldr_20261029_123113.csv
│   ├── ensayos_ldr_20261029_124647.csv
│   ├── ensayos_ldr_20261029_125205.csv
│   └── ensayos_ldr_20261029_125419.csv
└── datos_simulados/
    ├── diseno_A_SIMULADO.csv
    └── diseno_B_SIMULADO.csv
```

| Archivo | Función |
|---|---|
| `ldr_arduino/ldr_arduino.ino` | Controla el LED conectado al pin D8, lee la LDR en A0 y transmite ambos valores por el puerto serie. |
| `ldr.ui` | Interfaz editable con Qt Designer. |
| `ui_ldr.py` | Clase Python de la interfaz, generada a partir de `ldr.ui`. |
| `app_ldr.py` | Aplicación PySide6 para conectar con Arduino, controlar el LED, visualizar la lectura y registrar ensayos. |
| `analizar_ldr_roc.py` | Analiza un CSV de ensayos y calcula métricas y curvas ROC/precisión-recall. |
| `comparar_diseno_ldr.py` | Compara dos archivos CSV como dos conjuntos de datos/configuraciones. No es el script usado para la comparación de los cuatro umbrales actuales. |
| `analizar_cuatro_umbrales.py` | Analiza las cuatro adquisiciones incluidas en `datos/`, valida el orden de las condiciones y compara los cuatro umbrales. |
| `datos/` | CSV experimentales adquiridos el 29 de octubre de 2026. |
| `datos_simulados/` | Archivos de ejemplo simulados; no son mediciones experimentales. |

## 4. Material y conexiones

- Arduino Mega 2560 y cable USB.
- LED y resistencia de 330 Ω.
- Fotorresistencia (LDR) y resistencia de 10 kΩ.
- Protoboard y cables de conexión.
- Fuente de iluminación externa (por ejemplo, una linterna) para generar interferencia.

Conexión del divisor de tensión:

```text
+5 V ── LDR ──┬── A0 (Arduino Mega)
              │
             10 kΩ
              │
             GND

D8 ── 330 Ω ── ánodo del LED
               cátodo ── GND
```

La tierra del circuito debe ser común. Con esta configuración, el valor ADC tiende a aumentar cuando aumenta la iluminación recibida por la LDR. El Arduino Mega utiliza lecturas de 10 bits, de 0 a 1023.

## 5. Instalación y ejecución

Se requiere Python 3. Instalar las dependencias:

```bash
python -m pip install PySide6 pyserial numpy matplotlib
```

1. Abrir `ldr_arduino/ldr_arduino.ino` en Arduino IDE.
2. Seleccionar **Arduino Mega or Mega 2560**, elegir el puerto correspondiente y cargar el programa.
3. Cerrar el monitor serie del IDE antes de abrir la aplicación Python, porque ambos programas no deben ocupar simultáneamente el mismo puerto.
4. Abrir una terminal en la carpeta raíz del repositorio y ejecutar:

```bash
python app_ldr.py
```

Si se modifica `ldr.ui`, regenerar `ui_ldr.py` desde la carpeta raíz:

```bash
pyside6-uic ldr.ui -o ui_ldr.py
```

## 6. Uso de la aplicación Qt

La aplicación permite:

1. Buscar los puertos serie disponibles.
2. Conectarse o desconectarse del Arduino.
3. Encender y apagar el LED desde la interfaz.
4. Visualizar la lectura ADC, el estado de referencia del LED y la decisión del detector.
5. Ajustar el umbral durante la etapa de calibración.
6. Iniciar una evaluación, durante la cual el umbral queda bloqueado.
7. Registrar manualmente cada ensayo cuando la lectura es reciente y el estado del LED ya se estabilizó.
8. Finalizar la evaluación; los registros quedan guardados en un CSV.

La regla de decisión implementada en la aplicación es:

- **Detectado:** `ADC > umbral`.
- **No detectado:** `ADC <= umbral`.

Cada fila del CSV contiene:

```csv
ensayo,hora,led_referencia,adc_ldr,umbral_adc,decision_detectado,categoria
```

Donde `categoria` identifica el resultado como VP (verdadero positivo), FN (falso negativo), FP (falso positivo) o VN (verdadero negativo). El CSV conserva tanto la referencia como la lectura cruda; para construir curvas ROC se utilizan `led_referencia` y `adc_ldr`, no la decisión ya calculada con un umbral particular.

## 7. Protocolo de las cuatro adquisiciones experimentales

Los cuatro CSV incluidos en `datos/` son cuatro adquisiciones realizadas con distintos umbrales registrados:

| Archivo | Umbral registrado | Número de filas del CSV |
|---|---:|---:|
| `ensayos_ldr_20261029_123113.csv` | 200 | 40 |
| `ensayos_ldr_20261029_125205.csv` | 625 | 40 |
| `ensayos_ldr_20261029_124647.csv` | 630 | 41 |
| `ensayos_ldr_20261029_125419.csv` | 635 | 40 |

En cada adquisición, las 40 observaciones previstas se organizaron en cuatro bloques consecutivos de 10:

| Ensayos dentro de cada adquisición | Condición | Referencia esperada |
|---|---|---:|
| 1–10 | LED encendido, señal intensa | 1 |
| 11–20 | LED encendido, señal débil | 1 |
| 21–30 | LED apagado, poca interferencia | 0 |
| 31–40 | LED apagado, con interferencia | 0 |

El archivo `ensayos_ldr_20261029_124647.csv` contiene 41 filas. La observación adicional aparece en la posición 21 del archivo (ensayo 21, LED=1, ADC=680), entre el segundo y el tercer bloque esperado. Para realizar la comparación con el mismo número de observaciones por adquisición, el análisis automatizado excluye esa fila de los cálculos comparativos y la guarda identificada en `registro_extra_excluido.csv`. **El CSV original no se modifica.** Esta exclusión se basa en el orden de bloques descrito para el experimento; si la observación adicional correspondiera realmente a una de las condiciones previstas, habría que corregir la asignación y repetir el análisis.

## 8. Análisis de las cuatro adquisiciones y comparación de umbrales

Desde la carpeta raíz del repositorio, ejecutar:

```bash
python analizar_cuatro_umbrales.py
```

También se puede indicar explícitamente la carpeta de datos y la carpeta de salida:

```bash
python analizar_cuatro_umbrales.py datos --salida resultados_4_umbrales
```

El programa valida las columnas, los rangos de ADC y las etiquetas, asigna las condiciones según el orden de bloques y genera resultados en `resultados_4_umbrales/`:

- `detalle_40_ensayos_por_adquisicion.csv`: observaciones válidas con su condición asignada.
- `registro_extra_excluido.csv`: registro adicional excluido, si existe.
- `metricas_por_adquisicion.csv`: métricas con el umbral que estaba guardado en cada archivo y AUC ROC de cada adquisición.
- `comparacion_umbrales_mismos_datos.csv`: métricas al aplicar cada umbral (200, 625, 630 y 635) a cada adquisición y al conjunto combinado.
- `metricas_por_condicion_y_umbral.csv`: estadísticos ADC por condición y fracción detectada con cada umbral.
- `metricas_globales_160_datos.csv`: resumen global de las cuatro adquisiciones combinadas.
- `comparacion_ROC_adquisiciones.png`: curvas ROC de las cuatro adquisiciones.
- `ADC_por_condicion_y_adquisicion.png`: promedio y desviación estándar de ADC por condición y adquisición.
- `sensibilidad_especificidad_vs_umbral.png`: sensibilidad y especificidad frente al umbral para el conjunto combinado.

### Resultados principales obtenidos con los CSV incluidos

AUC ROC calculada por adquisición:

| Umbral registrado en el archivo | AUC ROC |
|---:|---:|
| 200 | 0.515 |
| 625 | 0.876 |
| 630 | 0.749 |
| 635 | 0.919 |

Comparación global al aplicar cada umbral a las mismas 160 observaciones válidas (40 por adquisición):

| Umbral evaluado | VP | FN | FP | VN | Sensibilidad | Especificidad | Índice de Youden |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 200 | 80 | 0 | 80 | 0 | 100.00 % | 0.00 % | 0.000 |
| 625 | 73 | 7 | 35 | 45 | 91.25 % | 56.25 % | 0.475 |
| 630 | 70 | 10 | 29 | 51 | 87.50 % | 63.75 % | 0.5125 |
| 635 | 69 | 11 | 27 | 53 | 86.25 % | 66.25 % | 0.525 |

Con el criterio del índice de Youden, el umbral 635 presenta el mayor equilibrio entre sensibilidad y especificidad de los cuatro valores evaluados. El umbral 630 mantiene una sensibilidad mayor, a cambio de una especificidad menor. El umbral 200 clasifica todas las observaciones como positivas, por lo que alcanza sensibilidad del 100 % pero especificidad del 0 %.

El AUC ROC se calcula a partir de las lecturas ADC y de las referencias reales, no del umbral guardado en el archivo. Cambiar el umbral de decisión no modifica el AUC de un conjunto fijo. Las diferencias de AUC de la tabla corresponden a diferencias entre las cuatro adquisiciones, no a un efecto causal del umbral sobre las lecturas del sensor. La comparación global de 160 observaciones es descriptiva y reúne cuatro adquisiciones realizadas bajo el mismo protocolo; no debe interpretarse automáticamente como 160 ensayos independientes.

Los resultados sugieren que 635 es el mejor de los cuatro umbrales según Youden en estos datos, mientras que 630 prioriza algo más la sensibilidad. No se debe declarar un umbral definitivo únicamente con estas mediciones: conviene validarlo con nuevas adquisiciones independientes.

## 10. Otros scripts incluidos

### Análisis individual de un CSV

```bash
python analizar_ldr_roc.py ruta/al/archivo.csv
```

El script permite analizar un archivo individual. Consultar las opciones disponibles con:

```bash
python analizar_ldr_roc.py --help
```

### Comparación de dos CSV

```bash
python comparar_diseno_ldr.py archivo_A.csv archivo_B.csv
```

Este script está preparado para comparar dos conjuntos CSV como configuraciones A y B. Los archivos de `datos_simulados/` son datos ficticios para probar este flujo; no representan las cuatro adquisiciones experimentales de `datos/` ni constituyen evidencia de una comparación física con y sin capuchón.