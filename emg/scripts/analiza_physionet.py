#!/usr/bin/env python3
"""Analiza los ejemplos de EMG de aguja de PhysioNet.

Procesa los registros que estén en ``--data-dir`` en formato WFDB (``emg_*.dat`` con su ``.hea``)
o en texto (``emg_*.txt``)
"""

from __future__ import annotations

import argparse
import urllib.error
import urllib.request
from pathlib import Path

from emg_core import ProcessingConfig, cargar_physionet_dat, cargar_physionet_txt, guardar_resultados, procesar_emg

BASE_URL = "https://physionet.org/files/emgdb/1.0.0"
REGISTROS = {
    "emg_healthy": "sin_enfermedad_neuromuscular",
    "emg_neuropathy": "neuropatia",
    "emg_myopathy": "miopatia",
}


def descargar(url: str, destino: Path) -> bool:
    destino.parent.mkdir(parents=True, exist_ok=True)
    try:
        urllib.request.urlretrieve(url, destino)
        return True
    except (urllib.error.URLError, OSError):
        return False


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data-dir", type=Path, default=Path("datos/physionet"))
    p.add_argument("--output-dir", type=Path, default=Path("resultados/physionet"))
    p.add_argument("--start", type=float, default=0.0, help="Inicio de la ventana [s]")
    p.add_argument("--duration", type=float, default=2.0, help="Duración común de la ventana [s]")
    p.add_argument("--notch", type=float, default=None)
    p.add_argument("--lowpass", type=float, default=450.0, help="Pasa-bajas [Hz]; útil para igualar el ancho de banda de otra fuente")
    p.add_argument("--tag", default="", help="Sufijo para los nombres de salida, por ejemplo _20-200Hz")
    p.add_argument("--blind", action="store_true", help="Oculta la condición en las salidas")
    return p


def cargar(registro: str, data_dir: Path):
    dat, txt = data_dir / f"{registro}.dat", data_dir / f"{registro}.txt"
    if dat.exists():
        return cargar_physionet_dat(dat), "dat"
    if not txt.exists() and not descargar(f"{BASE_URL}/{registro}.txt", txt):
        return None, None
    return cargar_physionet_txt(txt), "txt"


def main() -> None:
    args = parser().parse_args()
    config = ProcessingConfig(
        highpass_hz=20.0, lowpass_hz=args.lowpass, notch_hz=args.notch, envelope_hz=5.0,
        rms_window_ms=100.0, power_low_hz=20.0, power_high_hz=args.lowpass,
    )
    analizados = 0
    for indice, (registro, condicion) in enumerate(REGISTROS.items(), start=1):
        datos, formato = cargar(registro, args.data_dir)
        if datos is None:
            print(f"Omitido {registro}: no está en {args.data_dir} y no se pudo descargar.")
            continue
        t, x, fs = datos
        fin = args.start + args.duration
        mascara = (t >= args.start) & (t < fin)
        if mascara.sum() < 20:
            raise SystemExit(f"La ventana solicitada no existe en {registro}.")
        tw, xw = t[mascara] - t[mascara][0], x[mascara]
        resultados = procesar_emg(tw, xw, fs, config)
        etiqueta = (f"registro_{indice}" if args.blind else registro) + args.tag
        metadatos = {
            "fuente": "PhysioNet emgdb 1.0.0",
            "registro": etiqueta,
            "condicion": "oculta" if args.blind else condicion,
            "modalidad": "EMG de aguja",
            "unidad_senal": "mV",
            "separacion_mm": None,
            "ventana_inicio_s": args.start,
            "ventana_fin_s": fin,
            "formato_origen": formato,
            "pasabanda_hz": [20.0, args.lowpass],
            "url_fuente": f"{BASE_URL}/{registro}.txt",
        }
        guardar_resultados(resultados, args.output_dir, etiqueta, metadatos, config)
        print(f"Analizado: {etiqueta} (fs = {fs:g} Hz, ventana {args.start:g}-{fin:g} s)")
        analizados += 1
    if analizados == 0:
        raise SystemExit("No se analizó ningún registro de PhysioNet.")
    print(f"Resultados guardados en {args.output_dir}")


if __name__ == "__main__":
    main()
