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
    def test_repository_configs_enable_kgsl_with_single_owner_guard(self):
        report = verify(PRODUCTION, EXPERIMENT)
        self.assertEqual(report["result"], "PASS")
        self.assertEqual(report["production_drm_msm"], "y")
        self.assertIn("msm.skip_gpu=1", report["production_kgsl"])

    def test_rejects_missing_kgsl_in_production(self):
        production = PRODUCTION.read_text().replace("CONFIG_QCOM_KGSL=y\n", "")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "production.config"
            path.write_text(production)
            with self.assertRaisesRegex(ValueError, "production config must enable CONFIG_QCOM_KGSL=y"):
                verify(path, EXPERIMENT)

    def test_rejects_runtime_dtb_selector_in_chimera_installer(self):
        installer = SCRIPT.with_name("anykernel.sh")
        original = installer.read_text()
        try:
            installer.write_text(original + "\\nsh tools/select_beryllium_dtb.sh\\n")
            with self.assertRaisesRegex(ValueError, "must not dynamically select DTBs"):
                verify(PRODUCTION, EXPERIMENT)
        finally:
            installer.write_text(original)

    def test_rejects_missing_single_image_gz_dtb_payload(self):
        installer = SCRIPT.with_name("anykernel.sh")
        original = installer.read_text()
        try:
            installer.write_text(original.replace('[ -s "$AKHOME/Image.gz-dtb" ]', '[ -s "$AKHOME/other-image" ]'))
            with self.assertRaisesRegex(ValueError, "single root Image.gz-dtb"):
                verify(PRODUCTION, EXPERIMENT)
        finally:
            installer.write_text(original)

    def test_rejects_missing_gpu_single_owner_cmdline(self):
        installer = SCRIPT.with_name("anykernel.sh")
        original = installer.read_text()
        try:
            installer.write_text(original.replace('patch_cmdline "msm.skip_gpu" "msm.skip_gpu=1"', ""))
            with self.assertRaisesRegex(ValueError, "msm.skip_gpu=1"):
                verify(PRODUCTION, EXPERIMENT)
        finally:
            installer.write_text(original)

    def test_rejects_any_previous_boot_restore_or_snapshot_logic(self):
        installer = SCRIPT.with_name("anykernel.sh")
        original = installer.read_text()
        try:
            installer.write_text(original + "\\nBACKUP_DIR=/sdcard/SynThink-backups\\n")
            with self.assertRaisesRegex(ValueError, "must not create boot snapshots"):
                verify(PRODUCTION, EXPERIMENT)
        finally:
            installer.write_text(original)

    def test_restore_helper_source_must_not_exist(self):
        self.assertFalse(SCRIPT.with_name("restore_previous_boot.sh").exists())

    def test_rejects_experiment_without_downstream_kgsl(self):
        experiment = EXPERIMENT.read_text().replace("CONFIG_QCOM_KGSL=y\n", "")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "experiment.config"
            path.write_text(experiment)
            with self.assertRaisesRegex(ValueError, "KGSL reference config must explicitly enable CONFIG_QCOM_KGSL=y"):
                verify(PRODUCTION, path)

    def test_a630_legacy_sqe_is_explicitly_enabled_for_both_build_profiles(self):
        production = PRODUCTION.read_text()
        experiment = EXPERIMENT.read_text()
        self.assertIn("CONFIG_QCOM_KGSL_A630_LEGACY_SQE=y\n", production)
        self.assertIn("CONFIG_QCOM_KGSL_A630_LEGACY_SQE=y\n", experiment)

    def test_rejects_missing_manual_hook_in_production(self):
        production = PRODUCTION.read_text().replace("CONFIG_KSU_MANUAL_HOOK=y\n", "")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "production.config"
            path.write_text(production)
            with self.assertRaisesRegex(ValueError, "CONFIG_KSU_MANUAL_HOOK"):
                verify(path, EXPERIMENT)


if __name__ == "__main__":
    unittest.main(verbosity=2)
