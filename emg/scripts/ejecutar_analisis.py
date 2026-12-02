#!/usr/bin/env python3
"""Ejecuta todo el análisis a partir de ``config/analisis.csv`` y de los registros de ``datos/physionet/``.

Uso, desde la carpeta principal del repositorio:

    python scripts/ejecutar_analisis.py

Salida en ``resultados/``:
    vernier/, arduino/, physionet/, calidad/, comparacion/   resultados por fuente
    resumen_por_ventana.csv                                  una fila por ventana analizada
    repeticiones.csv                                         media, desviación y CV entre repeticiones y RMS contracción/reposo
    comandos_ejecutados.txt                                  comandos exactos
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SCRIPTS = RAIZ / "scripts"

COLUMNAS_PLANTILLA = [
    "fuente", "registro", "condicion", "separacion_mm", "ventana_inicio_s", "ventana_fin_s", "fs_hz",
    "rms", "mav", "potencia_espectral_banda", "frecuencia_media_hz", "frecuencia_mediana_hz",
    "cruces_por_cero", "longitud_forma_onda", "observacion",
]


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--manifest", type=Path, default=RAIZ / "config" / "analisis.csv")
    p.add_argument("--sin-physionet", action="store_true", help="No analiza los registros de PhysioNet")
    p.add_argument("--physionet-start", type=float, default=0.0)
    p.add_argument("--physionet-duration", type=float, default=2.0)
    p.add_argument("--vref", type=float, default=5.0, help="Referencia del ADC medida [V]")
    p.add_argument("--adc-bits", type=int, default=10)
    return p


def _texto(valor) -> str | None:
    if pd.isna(valor) or str(valor).strip() == "":
        return None
    return str(valor).strip()


def ejecutar(comando: list[str], bitacora: list[str]) -> None:
    visibles = ["python"] + comando[1:]  # no se guarda la ruta local del intérprete
    linea = " ".join(f'"{c}"' if (" " in c or "," == c) else c for c in visibles)
    bitacora.append(linea)
    print(">", linea)
    resultado = subprocess.run(comando, cwd=RAIZ, capture_output=True, text=True)
    if resultado.returncode != 0:
        print(resultado.stdout)
        print(resultado.stderr, file=sys.stderr)
        raise SystemExit(f"Falló: {linea}")
    aviso = [l for l in resultado.stderr.splitlines() if "Warning" in l]
    for l in aviso:
        print("   aviso:", l.strip())


def relativo(ruta: Path) -> str:
    try:
        return ruta.resolve().relative_to(RAIZ).as_posix()
    except ValueError:
        return str(ruta)


def main() -> None:
    args = parser().parse_args()
    base = RAIZ / "resultados"
    base.mkdir(parents=True, exist_ok=True)
    py = sys.executable
    bitacora: list[str] = ["# Comandos ejecutados desde la carpeta principal del repositorio"]

    manifiesto = pd.read_csv(args.manifest, comment="#", dtype=str, keep_default_na=False)
    resumenes = []
    for _, fila in manifiesto.iterrows():
        fuente = fila["fuente"].strip()
        salida = base / fuente.lower()
        cmd = [
            py, "scripts/analiza_csv.py", fila["archivo"].strip(),
            "--source", fuente,
            "--condition", fila["condicion"].strip(),
            "--subject-code", fila["codigo_sujeto"].strip() or "anonimo",
            "--signal-unit", fila["unidad"].strip(),
            "--highpass", fila["highpass_hz"].strip() or "20",
            "--lowpass", fila["lowpass_hz"].strip() or "450",
            "--output-dir", relativo(salida),
            "--name", fila["nombre"].strip(),
        ]
        for opcion, clave in (
            ("--spacing-mm", "separacion_mm"), ("--start", "inicio_s"), ("--end", "fin_s"),
            ("--time-column", "columna_tiempo"), ("--signal-column", "columna_senal"),
            ("--sep", "sep"), ("--notch", "notch_hz"),
        ):
            valor = _texto(fila[clave])
            if valor is not None:
                cmd += [opcion, valor]
        decimal = _texto(fila["decimal"])
        if decimal == ",":
            cmd += ["--decimal", ","]
        ejecutar(cmd, bitacora)

    archivos_arduino = sorted({f["archivo"].strip() for _, f in manifiesto.iterrows() if f["fuente"].strip().lower() == "arduino"})
    for archivo in archivos_arduino:
        fila0 = manifiesto[manifiesto["archivo"].str.strip() == archivo].iloc[0]
        cmd = [
            py, "scripts/calidad_arduino_csv.py", archivo,
            "--time-column", fila0["columna_tiempo"].strip(),
            "--voltage-column", fila0["columna_senal"].strip(),
            "--adc-bits", str(args.adc_bits), "--vref", str(args.vref),
            "--output-dir", relativo(base / "calidad"),
            "--name", Path(archivo).stem,
        ]
        ejecutar(cmd, bitacora)

    if not args.sin_physionet:
        # Registro completo (20-450 Hz) y recortado al ancho de banda de Arduino (20-200 Hz) y de Vernier (20-75 Hz).
        for extra in ([], ["--lowpass", "200", "--tag", "_20-200Hz"], ["--lowpass", "75", "--tag", "_20-75Hz"]):
            ejecutar([
                py, "scripts/analiza_physionet.py", "--start", str(args.physionet_start),
                "--duration", str(args.physionet_duration), "--output-dir", relativo(base / "physionet"), *extra,
            ], bitacora)

    filas = []
    for _, fila in manifiesto.iterrows():
        nombre = fila["nombre"].strip()
        resumen = pd.read_csv(next((base / fila["fuente"].strip().lower()).glob(f"{nombre}_resumen.csv")))
        r = resumen.iloc[0].to_dict()
        saturadas = ""
        if fila["fuente"].strip().lower() == "arduino":
            datos = pd.read_csv(RAIZ / fila["archivo"].strip())
            col_t, col_adc = fila["columna_tiempo"].strip(), "ADC_Raw" if "ADC_Raw" in datos.columns else "adc"
            m = (datos[col_t] >= float(fila["inicio_s"])) & (datos[col_t] <= float(fila["fin_s"]))
            niveles = 2 ** args.adc_bits
            saturadas = int((datos.loc[m, col_adc] >= niveles - 1).sum())
        obs = fila["observacion"].strip()
        if saturadas != "":
            obs = f"{obs}; muestras en codigo maximo: {saturadas}"
        filas.append({
            "fuente": fila["fuente"].strip(), "registro": nombre, "condicion": fila["condicion"].strip(),
            "separacion_mm": r.get("separacion_mm"), "ventana_inicio_s": r.get("ventana_inicio_s"),
            "ventana_fin_s": r.get("ventana_fin_s"), "fs_hz": round(float(r["fs_hz"]), 3),
            "rms": r["rms"], "mav": r["mav"], "potencia_espectral_banda": r["potencia_espectral_banda"],
            "frecuencia_media_hz": r["frecuencia_media_hz"], "frecuencia_mediana_hz": r["frecuencia_mediana_hz"],
            "cruces_por_cero": r["cruces_por_cero"], "longitud_forma_onda": r["longitud_forma_onda"],
            "observacion": obs, "unidad_senal": fila["unidad"].strip(),
        })
        resumenes.append(r)
    for ruta in sorted((base / "physionet").glob("*_resumen.csv")) if not args.sin_physionet else []:
        r = pd.read_csv(ruta).iloc[0].to_dict()
        meta = json.loads(ruta.with_name(ruta.name.replace("_resumen.csv", "_metricas.json")).read_text(encoding="utf-8"))
        filas.append({
            "fuente": "PhysioNet", "registro": meta["registro"], "condicion": meta["condicion"],
            "separacion_mm": None, "ventana_inicio_s": r.get("ventana_inicio_s"), "ventana_fin_s": r.get("ventana_fin_s"),
            "fs_hz": round(float(r["fs_hz"]), 3), "rms": r["rms"], "mav": r["mav"],
            "potencia_espectral_banda": r["potencia_espectral_banda"], "frecuencia_media_hz": r["frecuencia_media_hz"],
            "frecuencia_mediana_hz": r["frecuencia_mediana_hz"], "cruces_por_cero": r["cruces_por_cero"],
            "longitud_forma_onda": r["longitud_forma_onda"], "observacion": "EMG de aguja concéntrica de 25 mm en tibial anterior; pasa-banda %g-%g Hz" % tuple(meta.get("pasabanda_hz", [20, 450])),
            "unidad_senal": "mV",
        })
    tabla = pd.DataFrame(filas)
    tabla.to_csv(base / "resumen_por_ventana.csv", index=False)

    filas_rep = []
    for (fuente, sep), grupo in tabla.groupby(["fuente", "separacion_mm"], dropna=False):
        contr = grupo[grupo["condicion"].str.startswith("contraccion")]
        repo = grupo[grupo["condicion"] == "reposo"]
        for metrica in ("rms", "mav", "frecuencia_media_hz", "frecuencia_mediana_hz", "potencia_espectral_banda"):
            v = pd.to_numeric(contr[metrica], errors="coerce").dropna()
            if len(v) == 0:
                continue
            media, desv = float(v.mean()), float(v.std(ddof=1)) if len(v) > 1 else float("nan")
            fila_rep = {
                "fuente": fuente, "separacion_mm": sep, "metrica": metrica, "n_repeticiones_contraccion": len(v),
                "media": media, "desviacion_estandar": desv,
                "cv_pct": 100 * desv / media if media and np.isfinite(desv) else float("nan"),
            }
            if metrica == "rms" and len(repo):
                fila_rep["rms_contraccion_sobre_rms_reposo"] = media / float(pd.to_numeric(repo["rms"]).mean())
            filas_rep.append(fila_rep)
    pd.DataFrame(filas_rep).to_csv(base / "repeticiones.csv", index=False)

    (base / "comparacion").mkdir(exist_ok=True)
    for (fuente, sep), grupo in tabla.groupby(["fuente", "separacion_mm"], dropna=False):
        if not (grupo["condicion"] == "reposo").any() or not grupo["condicion"].str.startswith("contraccion").any():
            continue
        fig, eje = plt.subplots(figsize=(9, 5), constrained_layout=True)
        for _, g in grupo.iterrows():
            psd = pd.read_csv(base / fuente.lower() / f"{g['registro']}_psd.csv")
            es_reposo = g["condicion"] == "reposo"
            eje.semilogy(psd["frecuencia_hz"], np.maximum(psd["psd"], 1e-20), lw=1.0,
                         color="#7f7f7f" if es_reposo else None, ls="--" if es_reposo else "-", label=g["registro"])
        unidad = grupo["unidad_senal"].iloc[0]
        eje.set(xlabel="Frecuencia [Hz]", ylabel=f"PSD [{unidad}²/Hz]",
                title=f"{fuente}, separación {sep} mm: reposo (discontinua) frente a contracción")
        eje.grid(alpha=0.3, which="both")
        eje.legend(fontsize=8)
        fig.savefig(base / "comparacion" / f"psd_reposo_vs_contraccion_{fuente}_d{float(sep):g}mm.png", dpi=180)
        plt.close(fig)

    ejecutar([py, "scripts/comparar_resultados.py", relativo(base), "--output-dir", relativo(base / "comparacion")], bitacora)
    (base / "comandos_ejecutados.txt").write_text("\n".join(bitacora) + "\n", encoding="utf-8")
    print(f"\nListo. Resultados en {relativo(base)}")


if __name__ == "__main__":
    main()
