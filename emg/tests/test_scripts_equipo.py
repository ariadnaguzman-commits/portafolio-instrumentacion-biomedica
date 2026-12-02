from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SCRIPTS = RAIZ / "scripts"


def ejecutar(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=RAIZ, capture_output=True, text=True)


class TestCalidadArduino(unittest.TestCase):
    def test_segmentos_saturacion_y_polaridad(self):
        fs = 500.0
        t = np.arange(0, 30, 1 / fs)
        rng = np.random.default_rng(0)
        adc = np.full(len(t), 220.0) + rng.integers(0, 2, len(t))
        for ini, fin in ((5, 12), (18, 26)):
            m = (t >= ini) & (t < fin)
            adc[m] = 220 + np.abs(rng.normal(0, 150, m.sum()))
        adc = np.clip(np.round(adc), 0, 1023)
        adc[int(6 * fs)] = 1023
        with tempfile.TemporaryDirectory() as tmp:
            csv = Path(tmp) / "sint.csv"
            pd.DataFrame({"Tiempo_s": t, "ADC_Raw": adc, "Voltaje_V": adc * 5 / 1023}).to_csv(csv, index=False)
            r = ejecutar(str(SCRIPTS / "calidad_arduino_csv.py"), str(csv), "--output-dir", tmp, "--name", "s")
            self.assertEqual(r.returncode, 0, r.stderr)
            m = json.loads((Path(tmp) / "s_calidad.json").read_text(encoding="utf-8"))
            self.assertEqual(m["segmentos_actividad"], 2)
            self.assertEqual(m["muestras_perdidas_estimadas"], 0)
            self.assertEqual(m["muestras_en_codigo_maximo"], 1)
            self.assertAlmostEqual(m["fs_real_hz"], 500.0, places=3)
            self.assertEqual(m["fraccion_actividad_por_debajo_del_reposo"], 0.0)


class TestPhysionetDat(unittest.TestCase):
    def test_lectura_wfdb_formato_16(self):
        sys.path.insert(0, str(SCRIPTS))
        from emg_core import cargar_physionet_dat

        adu = np.array([-333, 0, 10000, -5000], dtype="<i2")
        with tempfile.TemporaryDirectory() as tmp:
            dat = Path(tmp) / "reg.dat"
            adu.tofile(dat)
            (Path(tmp) / "reg.hea").write_text("reg 1 4000 4\nreg.dat 16 10000/mV 16 0 -333 0 0 EMG\n", encoding="utf-8")
            t, x, fs = cargar_physionet_dat(dat)
            self.assertEqual(fs, 4000.0)
            self.assertTrue(np.allclose(x, [-0.0333, 0.0, 1.0, -0.5]))
            self.assertAlmostEqual(t[1], 1 / 4000)


if __name__ == "__main__":
    unittest.main()
