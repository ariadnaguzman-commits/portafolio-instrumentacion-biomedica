# Bloque 3: Electroencefalografía (EEG)

## Objetivo
Documentar el registro y análisis instrumental de señales EEG de superficie mediante **BIOPAC**, **Backyard Brains** y **PhysioNet**, enfocándose en montaje, referencia, banda de análisis, artefactos, reactividad alfa ($R_\alpha$) y respuesta ligada a estímulo sin fines diagnósticos clínicos.

## Procedimiento
- **EEG espontáneo y reactividad alfa (BIOPAC y PhysioNet):** análisis de ventanas limpias comparables (p. ej., 10 s) en condiciones de ojos abiertos y ojos cerrados, estimación de densidad espectral de potencia (PSD), potencia alfa (8–13 Hz) y cálculo de $R_\alpha = P_\alpha(\text{ojos cerrados}) / P_\alpha(\text{ojos abiertos})$ dentro de cada sistema.
- **Respuesta evocada (Backyard Brains):** registro sincronizado con estímulo, inspección de eventos y ensayos, alineación y promediado de ensayos para evaluar repetibilidad y reducción de ruido aleatorio, registrando metadatos y observaciones.
- **Privacidad:** los registros crudos y datos identificables quedan fuera del repositorio público; en `eeg/resultados/` se conservan únicamente evidencias derivadas y capturas limpias.

## Resultados principales
- Las figuras de tiempo/PSD, capturas y tablas de metadatos/mediciones disponibles se colocan en `eeg/resultados/`.
- Se registran electrodos/canal, referencia, frecuencia de muestreo, unidades, filtros, eventos y artefactos observados (parpadeo/EOG, EMG facial, movimiento, mal contacto, 60 Hz o saturación).

## Conclusiones
- El EEG superficial tiene amplitudes del orden de microvoltios y depende fuertemente del montaje, la referencia, la impedancia/contacto de electrodos y los artefactos, por lo que $R_\alpha$ debe interpretarse dentro de cada cadena de medición y sin comparar amplitudes absolutas directamente entre equipos distintos.
