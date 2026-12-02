#!/usr/bin/env python3
"""Analiza cuatro adquisiciones del detector LED-LDR con cuatro umbrales.

Cada CSV debe contener las 40 observaciones válidas en este orden:
  1-10 LED encendido, señal intensa (referencia 1)
 11-20 LED encendido, señal débil (referencia 1)
 21-30 LED apagado, poca interferencia (referencia 0)
 31-40 LED apagado, con interferencia (referencia 0)

El CSV ensayos_ldr_20261029_124647.csv contiene 41 filas de datos. Su fila
21 (ensayo=21, LED=1, ADC=680) es un registro adicional entre bloques y se
excluye de los análisis comparativos para conservar los 40 ensayos previstos.
Se conserva en el archivo de detalle con la marca "EXCLUIDO_REGISTRO_EXTRA".

IMPORTANTE: el umbral guardado en cada archivo NO modifica la lectura ADC ni
el AUC. Para comparar umbrales justamente, el programa aplica los cuatro
umbrales (200, 625, 630 y 635) a los mismos datos de cada archivo y al conjunto
combinado de las cuatro adquisiciones.

Uso desde la carpeta del proyecto:
  python analizar_cuatro_umbrales.py
  python analizar_cuatro_umbrales.py datos --salida resultados_4_umbrales

Dependencias: numpy y matplotlib.
"""
from __future__ import annotations
import argparse
import csv
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

CONDICIONES = [
    ("LED_encendido_senal_intensa", 1),
    ("LED_encendido_senal_debil", 1),
    ("LED_apagado_poca_interferencia", 0),
    ("LED_apagado_con_interferencia", 0),
]


def leer_csv(ruta: Path):
    filas = []
    with ruta.open("r", encoding="utf-8-sig", newline="") as f:
        lector = csv.DictReader(f)
        requeridas = {"ensayo", "led_referencia", "adc_ldr", "umbral_adc"}
        if not lector.fieldnames or not requeridas.issubset(lector.fieldnames):
            raise ValueError(f"{ruta.name}: faltan columnas {sorted(requeridas)}")
        for num, fila in enumerate(lector, start=2):
            try:
                r = {"ensayo": int(fila["ensayo"]),
                     "led_referencia": int(fila["led_referencia"]),
                     "adc_ldr": int(fila["adc_ldr"]),
                     "umbral_adc": int(fila["umbral_adc"])}
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{ruta.name}, fila CSV {num}: dato no entero") from exc
            if r["led_referencia"] not in (0, 1) or not 0 <= r["adc_ldr"] <= 1023 or not 0 <= r["umbral_adc"] <= 1023:
                raise ValueError(f"{ruta.name}, fila CSV {num}: valor fuera de rango")
            filas.append(r)
    if len(filas) not in (40, 41):
        raise ValueError(f"{ruta.name}: se esperaban 40 filas válidas (o 41 con un registro extra conocido); hay {len(filas)}")
    umbrales = {r["umbral_adc"] for r in filas}
    if len(umbrales) != 1:
        raise ValueError(f"{ruta.name}: se esperaba un umbral fijo; se encontraron {umbrales}")
    umbral_guardado = umbrales.pop()

    excluidas = []
    if len(filas) == 41:
        # El archivo identificado tiene un registro adicional justo después
        # de las primeras 20 observaciones; LED sigue encendido en esa fila.
        extra = filas.pop(20)
        if extra["led_referencia"] != 1:
            raise ValueError(f"{ruta.name}: la fila extra esperada (registro 21) no tiene LED=1; revisar manualmente")
        extra["condicion"] = "EXCLUIDO_REGISTRO_EXTRA"
        extra["archivo"] = ruta.name
        excluidas.append(extra)
    return filas, umbral_guardado, excluidas


def asignar_condiciones(filas, nombre):
    datos = []
    for i, fila in enumerate(filas):
        r = dict(fila)
        condicion, esperado = CONDICIONES[i // 10]
        r["condicion"] = condicion
        r["referencia_esperada"] = esperado
        r["coincide_referencia"] = int(r["led_referencia"] == esperado)
        r["archivo"] = nombre
        datos.append(r)
    return datos


def metricas(y, x, umbral):
    pred = x > umbral
    vp = int(np.sum((y == 1) & pred))
    fn = int(np.sum((y == 1) & ~pred))
    fp = int(np.sum((y == 0) & pred))
    vn = int(np.sum((y == 0) & ~pred))
    sens = vp / (vp + fn) if vp + fn else float("nan")
    esp = vn / (vn + fp) if vn + fp else float("nan")
    prec = vp / (vp + fp) if vp + fp else float("nan")
    f1 = 2 * vp / (2 * vp + fp + fn) if 2 * vp + fp + fn else float("nan")
    return {"VP": vp, "FN": fn, "FP": fp, "VN": vn,
            "sensibilidad": sens, "especificidad": esp,
            "precision": prec, "F1": f1}


def roc(y, x):
    pos = int(np.sum(y == 1)); neg = int(np.sum(y == 0))
    if not pos or not neg:
        return np.array([0., 1.]), np.array([0., 1.]), float("nan")
    umbrales = [float("inf")] + sorted(set(x.tolist()), reverse=True) + [float("-inf")]
    fpr, tpr = [], []
    for u in umbrales:
        pred = x > u
        fpr.append(np.sum((y == 0) & pred) / neg)
        tpr.append(np.sum((y == 1) & pred) / pos)
    fpr, tpr = np.asarray(fpr), np.asarray(tpr)
    integrar = np.trapezoid if hasattr(np, "trapezoid") else np.trapz
    return fpr, tpr, float(integrar(tpr, fpr))


def guardar_csv(ruta, filas):
    if not filas:
        return
    with ruta.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader(); w.writerows(filas)


def analizar(carpeta: Path, salida: Path):
    archivos = sorted(carpeta.glob("*.csv"))
    # No incorporar los CSV de datos simulados si el usuario apunta a otra carpeta.
    if not archivos:
        raise FileNotFoundError(f"No hay CSV en {carpeta}")
    salida.mkdir(parents=True, exist_ok=True)
    detalle, excluidos, resumen_archivo, resumen_cond, matriz = [], [], [], [], []
    conjuntos = []
    figroc, axroc = plt.subplots(figsize=(7, 6))

    for ruta in archivos:
        filas, umbral_guardado, extras = leer_csv(ruta)
        datos = asignar_condiciones(filas, ruta.name)
        detalle.extend(datos); excluidos.extend(extras)
        y = np.array([r["led_referencia"] for r in datos], dtype=int)
        x = np.array([r["adc_ldr"] for r in datos], dtype=int)
        if len(y) != 40 or int(y.sum()) != 20:
            raise ValueError(f"{ruta.name}: tras excluir el registro extra deben quedar 40 ensayos, 20 positivos y 20 negativos")
        if not all(r["coincide_referencia"] for r in datos):
            malos = [r["ensayo"] for r in datos if not r["coincide_referencia"]]
            raise ValueError(f"{ruta.name}: etiquetas LED no coinciden con el orden declarado en ensayos {malos}")
        conjuntos.append((ruta.name, y, x, umbral_guardado, datos))
        fpr, tpr, auc = roc(y, x)
        axroc.plot(fpr, tpr, marker=".", label=f"{ruta.name[-10:-4]} (AUC={auc:.3f})")
        m = metricas(y, x, umbral_guardado)
        resumen_archivo.append({"archivo": ruta.name, "N": len(y), "umbral_guardado": umbral_guardado,
                                "positivos": int(y.sum()), "negativos": int(len(y)-y.sum()),
                                "AUC_ROC": auc, **m})

        # Comparación controlada: aplicar TODOS los umbrales a las MISMAS lecturas.
        for u in sorted({c[3] for c in conjuntos} | {200, 625, 630, 635}):
            mm = metricas(y, x, u)
            matriz.append({"conjunto": ruta.name, "N": len(y), "umbral_evaluado": u, **mm})

        for condicion, esperado in CONDICIONES:
            grupo = [r for r in datos if r["condicion"] == condicion]
            gx = np.array([r["adc_ldr"] for r in grupo], dtype=float)
            for u in (200, 625, 630, 635):
                pred = gx > u
                resumen_cond.append({"archivo": ruta.name, "condicion": condicion,
                    "referencia_esperada": esperado, "n": len(gx), "umbral_evaluado": u,
                    "ADC_media": float(np.mean(gx)),
                    "ADC_desv_std": float(np.std(gx, ddof=1)),
                    "ADC_min": int(np.min(gx)), "ADC_max": int(np.max(gx)),
                    "fraccion_detectada": float(np.mean(pred))})

    # Completar tabla umbral x conjunto, ahora con la lista global de umbrales.
    matriz = []
    umbrales = (200, 625, 630, 635)
    for nombre, y, x, guardado, datos in conjuntos:
        for u in umbrales:
            matriz.append({"conjunto": nombre, "N": len(y), "umbral_evaluado": u,
                           "umbral_guardado_en_archivo": guardado, **metricas(y, x, u)})
    y_total = np.concatenate([c[1] for c in conjuntos])
    x_total = np.concatenate([c[2] for c in conjuntos])
    for u in umbrales:
        matriz.append({"conjunto": "TODAS_LAS_ADQUISICIONES", "N": len(y_total),
                       "umbral_evaluado": u, "umbral_guardado_en_archivo": "no_aplica",
                       **metricas(y_total, x_total, u)})

    axroc.plot([0, 1], [0, 1], "--", color="gray", label="Azar")
    axroc.set(xlim=(0, 1), ylim=(0, 1.02), xlabel="Tasa de falsos positivos (1 - especificidad)",
              ylabel="Sensibilidad", title="ROC por adquisición (independiente del umbral guardado)")
    axroc.grid(alpha=.25); axroc.legend(); figroc.tight_layout()
    figroc.savefig(salida / "comparacion_ROC_adquisiciones.png", dpi=180)
    plt.close(figroc)

    # ADC por condición: un panel por archivo evita ocultar la dispersión entre repeticiones.
    fig, axes = plt.subplots(2, 2, figsize=(11, 8), sharey=True)
    for ax, (nombre, y, x, u, datos) in zip(axes.flat, conjuntos):
        medias = [np.mean([r["adc_ldr"] for r in datos if r["condicion"] == c[0]]) for c in CONDICIONES]
        desv = [np.std([r["adc_ldr"] for r in datos if r["condicion"] == c[0]], ddof=1) for c in CONDICIONES]
        ax.bar(range(4), medias, yerr=desv, capsize=4)
        ax.set_title(f"{nombre}\nUmbral registrado: {u}")
        ax.set_xticks(range(4), ["LED ON\nintensa", "LED ON\ndébil", "LED OFF\npoca int.", "LED OFF\ninterf."], fontsize=8)
        ax.grid(axis="y", alpha=.2)
    fig.supylabel("ADC promedio ± desviación estándar")
    fig.tight_layout(); fig.savefig(salida / "ADC_por_condicion_y_adquisicion.png", dpi=180); plt.close(fig)

    # Métricas globales en función del umbral, aplicados a las mismas 160 lecturas.
    globales = []
    for u in umbrales:
        globales.append({"umbral": u, **metricas(y_total, x_total, u)})
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot([r["umbral"] for r in globales], [r["sensibilidad"] for r in globales], marker="o", label="Sensibilidad")
    ax.plot([r["umbral"] for r in globales], [r["especificidad"] for r in globales], marker="o", label="Especificidad")
    ax.set(xlabel="Umbral ADC", ylabel="Proporción", ylim=(0, 1.05), title="Efecto del umbral sobre las mismas 160 observaciones")
    ax.grid(alpha=.25); ax.legend(); fig.tight_layout()
    fig.savefig(salida / "sensibilidad_especificidad_vs_umbral.png", dpi=180); plt.close(fig)

    guardar_csv(salida / "detalle_40_ensayos_por_adquisicion.csv", detalle)
    guardar_csv(salida / "registro_extra_excluido.csv", excluidos)
    guardar_csv(salida / "metricas_por_adquisicion.csv", resumen_archivo)
    guardar_csv(salida / "comparacion_umbrales_mismos_datos.csv", matriz)
    guardar_csv(salida / "metricas_por_condicion_y_umbral.csv", resumen_cond)
    guardar_csv(salida / "metricas_globales_160_datos.csv", globales)

    print("\nAUC POR ADQUISICIÓN (el AUC no depende del umbral guardado)")
    for r in resumen_archivo:
        print(f"{r['archivo']}: umbral registrado={r['umbral_guardado']}, N={r['N']}, AUC={r['AUC_ROC']:.3f}")
    print("\nCOMPARACIÓN DE UMBRALES SOBRE LOS MISMOS 160 DATOS")
    for r in globales:
        print(f"U={r['umbral']}: VP={r['VP']} FN={r['FN']} FP={r['FP']} VN={r['VN']} | Se={r['sensibilidad']:.1%} Sp={r['especificidad']:.1%}")
    if excluidos:
        print(f"\nSe excluyó de los análisis comparativos {len(excluidos)} registro extra; está documentado en registro_extra_excluido.csv")
    print(f"\nResultados guardados en: {salida.resolve()}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("carpeta", nargs="?", type=Path, default=Path(__file__).resolve().parent / "datos")
    p.add_argument("--salida", type=Path, default=Path("resultados_4_umbrales"))
    a = p.parse_args()
    analizar(a.carpeta, a.salida)

if __name__ == "__main__":
    main()
