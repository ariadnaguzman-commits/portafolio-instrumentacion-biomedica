# Práctica de electromiografía: Vernier, Arduino y PhysioNet

Análisis de señales EMG obtenidas con un sensor Vernier, con un sensor analógico más Arduino Uno y con un registro
de EMG de aguja de PhysioNet, aplicando el mismo procesamiento a todas.

 La pregunta original era cómo cambia la señal al variar la separación entre electrodos, sin embargo, en ambos
sistemas sólo se obtuvo señal a 20 mm, de modo que el efecto de la separación no fue evaluda. El informe
documenta: contracción frente a reposo, repetibilidad, adquisición con Arduino y comparación con PhysioNet a 
igual ancho de banda.

 **Informe:** [`informes/informe.md`](informes/informe.md)

## Estructura

```text
config/       analisis.csv (ventanas y parámetros)
scripts/      código de procesamiento y análisis
tests/        pruebas automáticas
resultados/   métricas, PSD, figuras por ventana, tablas y comparaciones
figuras/      figuras del informe
informes/     informe
datos/        carpetas locales de datos (no se publican)
```

## Reproducir

```bash
pip install -r requirements.txt          # o: conda env create -f environment.yml
```

Copie los datos a las carpetas locales, con estos nombres:

- `datos/crudos/vernier_d20.csv` (exportación de Graphical Analysis; canal `Latest: Potential (mV)`)
- `datos/crudos/arduino_d20.csv` (columnas `Tiempo_s`, `ADC_Raw`, `Voltaje_V`)
- `datos/physionet/emg_healthy.dat` y `emg_healthy.hea` (base *Examples of Electromyograms* 1.0.0)

y ejecute:

```bash
python scripts/ejecutar_analisis.py
python -m unittest discover -s tests
```

`ejecutar_analisis.py` lee `config/analisis.csv`, llama a `analiza_csv.py`, `calidad_arduino_csv.py`,
`analiza_physionet.py` y `comparar_resultados.py`, y escribe todo en `resultados/` junto con
`comandos_ejecutados.txt`. Para analizar otra ventana o registro basta con agregar una fila a `config/analisis.csv`.

## Datos

Los CSV crudos de participantes y las series procesadas muestra por muestra no se publican (los excluye
`.gitignore`). Sí se publican métricas, PSD, figuras y tablas. En los archivos, el participante se identifica sólo con el
código `S01`.

La adquisición con Arduino se hizo con un programa propio a 500 Hz y 115200 baudios sobre `A0`, el cual se encuentra en `\scripts\Adquisicion.py`

## Fuente y licencia

- Datos de EMG de aguja: Goldberger AL *et al.* PhysioBank, PhysioToolkit, and PhysioNet. *Circulation* 101(23):e215–e220, 2000.
  Base *Examples of Electromyograms* 1.0.0, <https://physionet.org/content/emgdb/1.0.0/>.
- Los programas `emg_core.py`, `analiza_csv.py` y `comparar_resultados.py` derivan del material del curso de Instrumentación
  Biomédica de Alejandro Villarreal López (licencia MIT, ver [`LICENSE`](LICENSE)). `ejecutar_analisis.py`,
  `calidad_arduino_csv.py` y la lectura de registros WFDB en `analiza_physionet.py` fueron añadidos para este trabajo.
