#!/usr/bin/env python3
"""Evalúa la calidad de un CSV de Arduino y propone ventanas de reposo/contracción.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import signal
from scipy.integrate import trapezoid

NOMBRES_TIEMPO = ("tiempo_s", "Tiempo_s", "time_s", "t_s")
NOMBRES_ADC = ("adc", "ADC_Raw", "ADC", "adc_raw")
NOMBRES_VOLTAJE = ("voltaje_v", "Voltaje_V", "voltage_v")


def _buscar(columnas, candidatas, explicita):
    if explicita:
        if explicita not in columnas:
            raise SystemExit(f"No existe la columna '{explicita}'. Columnas: {list(columnas)}")
        return explicita
    for c in candidatas:
        if c in columnas:
            return c
    return None


def _segmentos(mascara: np.ndarray, t: np.ndarray, min_dur: float, min_hueco: float):
    """Convierte una máscara booleana en segmentos (inicio, fin), uniendo huecos cortos."""
    if not mascara.any():
        return []
    cambios = np.flatnonzero(np.diff(mascara.astype(int)))
    inicios = ([0] if mascara[0] else []) + [i + 1 for i in cambios if mascara[i + 1]]
    finales = [i for i in cambios if not mascara[i + 1]] + ([len(mascara) - 1] if mascara[-1] else [])
    segs = [[t[i0], t[i1]] for i0, i1 in zip(inicios, finales)]
    unidos = [segs[0]]
    for ini, fin in segs[1:]:
        if ini - unidos[-1][1] < min_hueco:
            unidos[-1][1] = fin
        else:
            unidos.append([ini, fin])
    return [(a, b) for a, b in unidos if b - a >= min_dur]


def _pico_60hz(x: np.ndarray, fs: float):
    """Cociente entre la PSD máxima en 59-61 Hz y la mediana de sus vecinos."""
    if len(x) < 2 * int(fs):
        return None
    nperseg = min(len(x), 2048)
    f, p = signal.welch(x - x.mean(), fs=fs, nperseg=nperseg)
    pico = (f >= 59.0) & (f <= 61.0)
    vecino = ((f >= 50.0) & (f < 57.0)) | ((f > 63.0) & (f <= 70.0))
    if not pico.any() or not vecino.any() or np.median(p[vecino]) <= 0:
        return None
    return float(p[pico].max() / np.median(p[vecino]))


def construir_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("archivo", type=Path)
    p.add_argument("--time-column", default=None)
    p.add_argument("--adc-column", default=None)
    p.add_argument("--voltage-column", default=None)
    p.add_argument("--adc-bits", type=int, default=10)
    p.add_argument("--vref", type=float, default=5.0)
    p.add_argument("--rest-window", type=float, default=5.0, help="Duración sugerida de ventanas de reposo [s]")
    p.add_argument("--active-window", type=float, default=10.0, help="Duración sugerida de ventanas de contracción [s]")
    p.add_argument("--margin", type=float, default=0.5, help="Margen respecto a cada transición [s]")
    p.add_argument("--active-onset-margin", type=float, default=1.0, help="Margen tras el inicio de cada contracción [s]")
    p.add_argument("--output-dir", type=Path, default=Path("resultados/calidad"))
    p.add_argument("--name", default=None)
    return p


def main() -> None:
    args = construir_parser().parse_args()
    tabla = pd.read_csv(args.archivo, comment="#")
    col_t = _buscar(tabla.columns, NOMBRES_TIEMPO, args.time_column)
    col_adc = _buscar(tabla.columns, NOMBRES_ADC, args.adc_column)
    col_v = _buscar(tabla.columns, NOMBRES_VOLTAJE, args.voltage_column)
    if col_t is None or col_adc is None:
        raise SystemExit("Se necesitan una columna de tiempo y una de códigos ADC.")

    t = tabla[col_t].to_numpy(float)
    adc = tabla[col_adc].to_numpy(float)
    niveles = 2 ** args.adc_bits
    lsb = args.vref / (niveles - 1)
    v = tabla[col_v].to_numpy(float) if col_v else adc * lsb
    fs_nominal_tabla = None

    dt = np.diff(t)
    dt_med = float(np.median(dt))
    fs_real = (len(t) - 1) / (t[-1] - t[0])
    huecos = dt > 1.5 * dt_med
    perdidas = int(np.sum(np.round(dt[huecos] / dt_med) - 1))
    esperadas = int(round((t[-1] - t[0]) / dt_med)) + 1

    # Ruido y nivel de reposo: bloques de 1 s con menor desviación estándar.
    bloque = max(2, int(round(fs_real)))
    n_bloques = len(v) // bloque
    desv = np.array([v[i * bloque:(i + 1) * bloque].std() for i in range(n_bloques)])
    medias = np.array([np.median(v[i * bloque:(i + 1) * bloque]) for i in range(n_bloques)])
    silenciosos = desv <= np.percentile(desv, 20)
    ruido_reposo = float(np.median(desv[silenciosos]))
    base_v = float(np.median(medias[silenciosos]))
    base_adc = float(np.median(adc[np.abs(v - base_v) < 3 * max(ruido_reposo, lsb)]))

    # Actividad: RMS móvil de 0.1 s respecto al nivel de reposo.
    ventana = max(3, int(round(0.1 * fs_real)))
    x = v - base_v
    rms_movil = np.sqrt(np.convolve(x**2, np.ones(ventana) / ventana, mode="same"))
    umbral = max(8.0 * ruido_reposo, 4.0 * lsb)
    activo = rms_movil > umbral
    segs_act = _segmentos(activo, t, min_dur=1.0, min_hueco=0.5)
    segs_rep = _segmentos(~activo, t, min_dur=1.0, min_hueco=0.0)

    filas = []
    for i, (a, b) in enumerate(segs_rep, 1):
        w0 = a + args.margin
        w1 = min(w0 + args.rest_window, b - args.margin)
        filas.append(("reposo", i, a, b, b - a, round(w0, 1), round(w1, 1), (w1 - w0) >= args.rest_window - 1e-9))
    for i, (a, b) in enumerate(segs_act, 1):
        w0 = a + args.active_onset_margin
        w1 = w0 + args.active_window
        filas.append(("actividad", i, a, b, b - a, round(w0 + 0.05, 1), round(w1 + 0.05, 1), w1 <= b + 1e-9 or w1 <= t[-1]))
    segmentos = pd.DataFrame(
        filas,
        columns=["tipo", "n", "inicio_s", "fin_s", "duracion_s", "ventana_sugerida_inicio_s", "ventana_sugerida_fin_s", "ventana_completa"],
    ).sort_values("inicio_s")

    en_actividad = np.zeros(len(t), bool)
    for a, b in segs_act:
        en_actividad |= (t >= a) & (t <= b)
    en_reposo = np.zeros(len(t), bool)
    for a, b in segs_rep:
        en_reposo |= (t >= a + args.margin) & (t <= b - args.margin)

    cerca_min = int(np.sum(adc <= 1))
    cerca_max = int(np.sum(adc >= niveles - 2))
    en_max = int(np.sum(adc >= niveles - 1))
    debajo_base = float(np.mean(v[en_actividad] < base_v - 2 * lsb)) if en_actividad.any() else None

    metricas = {
        "archivo": str(args.archivo),
        "muestras": int(len(t)),
        "muestras_esperadas_segun_periodo_mediano": esperadas,
        "duracion_s": float(t[-1] - t[0]),
        "fs_real_hz": float(fs_real),
        "periodo_mediano_us": dt_med * 1e6,
        "jitter_desviacion_estandar_us": float(dt.std() * 1e6),
        "jitter_pico_a_pico_us": float((dt.max() - dt.min()) * 1e6),
        "intervalos_mayores_a_1p5_periodos": int(huecos.sum()),
        "muestras_perdidas_estimadas": perdidas,
        "resolucion_adc_bits": args.adc_bits,
        "vref_v": args.vref,
        "lsb_mV": lsb * 1e3,
        "adc_min": int(adc.min()),
        "adc_max": int(adc.max()),
        "voltaje_min_v": float(v.min()),
        "voltaje_max_v": float(v.max()),
        "uso_del_intervalo_adc_pct": float((adc.max() - adc.min()) / (niveles - 1) * 100),
        "muestras_en_codigo_maximo": en_max,
        "muestras_cerca_de_riel_inferior": cerca_min,
        "muestras_cerca_de_riel_superior": cerca_max,
        "porcentaje_muestras_saturadas": float(100 * cerca_max / len(t)),
        "nivel_reposo_v": base_v,
        "nivel_reposo_adc": base_adc,
        "ruido_reposo_desviacion_estandar_mV": ruido_reposo * 1e3,
        "ruido_reposo_desviacion_estandar_LSB": ruido_reposo / lsb,
        "umbral_actividad_v": float(umbral),
        "fraccion_actividad_por_debajo_del_reposo": debajo_base,
        "interpretacion_polaridad": (
            "La señal en actividad no desciende por debajo del nivel de reposo: sólo hay excursión positiva "
            "(salida rectificada, recortada o con offset insuficiente). Verifique con osciloscopio."
            if debajo_base is not None and debajo_base < 0.001
            else "La señal en actividad cruza el nivel de reposo en ambos sentidos."
        ),
        "cociente_pico_60Hz_reposo": _pico_60hz(v[en_reposo], fs_real) if en_reposo.any() else None,
        "cociente_pico_60Hz_actividad": _pico_60hz(v[en_actividad], fs_real) if en_actividad.any() else None,
        "nota_60Hz": "Cociente de PSD máxima en 59-61 Hz entre la mediana en 50-57 y 63-70 Hz; un valor >> 1 indica componente estrecha.",
        "segmentos_actividad": int(len(segs_act)),
        "segmentos_reposo": int(len(segs_rep)),
    }

    nombre = args.name or args.archivo.stem
    args.output_dir.mkdir(parents=True, exist_ok=True)
    ruta_json = args.output_dir / f"{nombre}_calidad.json"
    ruta_json.write_text(json.dumps(metricas, indent=2, ensure_ascii=False), encoding="utf-8")
    ruta_seg = args.output_dir / f"{nombre}_segmentos.csv"
    segmentos.to_csv(ruta_seg, index=False)

    fig, ejes = plt.subplots(2, 1, figsize=(11, 7), constrained_layout=True, gridspec_kw={"height_ratios": [2, 1]})
    ejes[0].plot(t, v, lw=0.5, color="#1f4e79")
    for a, b in segs_act:
        ejes[0].axvspan(a, b, color="#d95f02", alpha=0.15)
    for a, b in segs_rep:
        ejes[0].axvspan(a, b, color="#7f7f7f", alpha=0.10)
    ejes[0].axhline(args.vref, color="k", ls="--", lw=0.8)
    ejes[0].axhline(0, color="k", ls="--", lw=0.8)
    ejes[0].axhline(base_v, color="#2ca02c", ls=":", lw=1.0, label=f"nivel de reposo = {base_v:.3f} V")
    sat = adc >= niveles - 1
    if sat.any():
        ejes[0].plot(t[sat], v[sat], "rv", ms=5, label=f"código máximo ({en_max} muestras)")
    ejes[0].set(xlabel="Tiempo [s]", ylabel="Voltaje en A0 [V]", title="Registro completo (naranja: actividad, gris: reposo; líneas discontinuas: límites del ADC)")
    ejes[0].set_ylim(-0.2, args.vref + 0.3)
    ejes[0].legend(loc="upper right")
    ejes[0].grid(alpha=0.25)

    if segs_act:
        a, b = segs_act[0]
        z0, z1 = a + 2.0, a + 3.5
        m = (t >= z0) & (t <= z1)
        ejes[1].plot(t[m], v[m], lw=0.8, color="#1f4e79")
        ejes[1].axhline(base_v, color="#2ca02c", ls=":", lw=1.0)
        ejes[1].set(xlabel="Tiempo [s]", ylabel="Voltaje [V]", title="Detalle de 1.5 s dentro de la primera contracción")
        ejes[1].grid(alpha=0.25)
    ruta_png = args.output_dir / f"{nombre}_calidad.png"
    fig.savefig(ruta_png, dpi=180)
    plt.close(fig)

    print("Calidad de la captura:")
    for clave in (
        "muestras", "duracion_s", "fs_real_hz", "jitter_pico_a_pico_us", "muestras_perdidas_estimadas",
        "adc_min", "adc_max", "muestras_en_codigo_maximo", "nivel_reposo_v", "ruido_reposo_desviacion_estandar_mV",
        "fraccion_actividad_por_debajo_del_reposo", "cociente_pico_60Hz_reposo", "cociente_pico_60Hz_actividad",
    ):
        print(f"  {clave}: {metricas[clave]}")
    print(segmentos.to_string(index=False))
    print(f"  json: {ruta_json}\n  segmentos: {ruta_seg}\n  figura: {ruta_png}")


if __name__ == "__main__":
    main()
