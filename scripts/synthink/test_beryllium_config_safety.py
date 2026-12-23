#!/usr/bin/env python3
import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("check_beryllium_config_safety.py")
SPEC = importlib.util.spec_from_file_location("beryllium_config_safety", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
verify = MODULE.verify

ROOT = Path(__file__).resolve().parents[2]
PRODUCTION = ROOT / "arch/arm64/configs/synthink_beryllium.config"
EXPERIMENT = ROOT / "arch/arm64/configs/synthink_beryllium_kgsl_experiment.config"


class BerylliumConfigSafetyTests(unittest.TestCase):
    def test_repository_configs_keep_kgsl_isolated(self):
        report = verify(PRODUCTION, EXPERIMENT)
        self.assertEqual(report["result"], "PASS")
        self.assertEqual(report["production_drm_msm"], "y")
        self.assertIn("disabled", report["production_kgsl"])

    def test_rejects_kgsl_enabled_in_production(self):
        production = PRODUCTION.read_text()
        production += "\nCONFIG_QCOM_KGSL=y\n"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "production.config"
            path.write_text(production)
            with self.assertRaisesRegex(ValueError, "unexpectedly enables CONFIG_QCOM_KGSL"):
                verify(path, EXPERIMENT)

    def test_rejects_experiment_without_kgsl_upstream(self):
        experiment = EXPERIMENT.read_text().replace("CONFIG_QCOM_KGSL_UPSTREAM=y\n", "")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "experiment.config"
            path.write_text(experiment)
            with self.assertRaisesRegex(ValueError, "CONFIG_QCOM_KGSL_UPSTREAM=y"):
                verify(PRODUCTION, path)

    def test_rejects_missing_manual_hook_in_production(self):
        production = PRODUCTION.read_text().replace("CONFIG_KSU_MANUAL_HOOK=y\n", "")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "production.config"
            path.write_text(production)
            with self.assertRaisesRegex(ValueError, "CONFIG_KSU_MANUAL_HOOK"):
                verify(path, EXPERIMENT)


if __name__ == "__main__":
    unittest.main(verbosity=2)
