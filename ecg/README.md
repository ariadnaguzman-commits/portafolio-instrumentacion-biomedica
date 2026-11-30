# Bloque 1: Electrocardiografía (ECG)

## Objetivo
Documentar y comparar el registro y análisis instrumental de señales ECG entre **BIOPAC**, **Vernier** y **PhysioNet** aplicando un procedimiento común de evaluación técnica sin realizar diagnóstico clínico.

## Procedimiento y estaciones
- **Estación C (PhysioNet):** revisión del registro de referencia para fijar el análisis en un segmento de ~10 s, identificar ondas R consecutivas, calcular intervalos $RR_i$ y frecuencia cardíaca ($FC_i = 60 / RR_i$), estimar la amplitud de R y evaluar la calidad del trazo (línea basal, claridad de QRS, ruido y artefactos).
- **Estación A (BIOPAC):** registro en reposo (~30 s), documentación de derivaciones/configuración, frecuencia de muestreo, filtros y escala/unidades, aplicando el mismo procedimiento en un segmento de ~10 s.
- **Estación B (Vernier):** registro en reposo (~30 s) con un sistema alternativo, documentación de configuración y aplicación del mismo procedimiento en un segmento de ~10 s.

## Resultados principales
- Las figuras, capturas y tablas comparativas se guardan en `ecg/resultados/`.
- Se contrastan frecuencia de muestreo, derivación/montaje, duración analizada (~10 s), $\overline{RR}$, $\overline{FC}$, amplitud de R, estabilidad de línea basal y ruido/artefactos entre las tres fuentes.

## Conclusiones
- Las diferencias entre las tres fuentes reflejan el sujeto, la derivación/colocación de electrodos, las escalas/unidades y la cadena de adquisición, sin implicar que un sistema sea "mejor" que otro.
- Registrar metadatos y calidad instrumental es esencial para interpretar las mediciones de forma trazable.
