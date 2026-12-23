#!/usr/bin/env python3
import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("analyze_boot_failure.py")
SPEC = importlib.util.spec_from_file_location("boot_failure", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class BootFailureAnalysisTests(unittest.TestCase):
    def test_blocks_when_no_previous_boot_log_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = MODULE.analyze_failure_evidence(Path(tmp))
        self.assertEqual(report["result"], "BLOCKED_NO_PREVIOUS_BOOT_LOG")

    def test_detects_kernel_panic_from_pstore(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pstore").mkdir()
            (root / "pstore/console-ramoops-0").write_text(
                "Linux version 6.18.70\nKernel panic - not syncing: test panic\n"
            )
            report = MODULE.analyze_failure_evidence(root)
        self.assertEqual(report["result"], "FAIL_FATAL_KERNEL_SIGNATURE")
        self.assertTrue(report["fatal_signature_found"])

    def test_detects_fatal_signature_in_last_kmsg(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "last_kmsg.txt").write_text(
                "watchdog bite: CPU stuck\n"
            )
            report = MODULE.analyze_failure_evidence(root)
        self.assertEqual(report["result"], "FAIL_FATAL_KERNEL_SIGNATURE")
        self.assertEqual(report["fatal_matches"][0]["file"], "last_kmsg.txt")

    def test_ignores_empty_pstore_files_and_recovery_dmesg(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pstore").mkdir()
            (root / "pstore/console-ramoops-0").write_text("")
            (root / "recovery-dmesg.txt").write_text(
                "Kernel panic - not syncing: recovery kernel only\\n"
            )
            report = MODULE.analyze_failure_evidence(root)
        self.assertEqual(report["result"], "BLOCKED_NO_PREVIOUS_BOOT_LOG")
        self.assertFalse(report["fatal_signature_found"])

    def test_no_panic_is_inconclusive_not_boot_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pstore").mkdir()
            (root / "pstore/dmesg-ramoops-0").write_text(
                "Linux version 6.18.70\nStarting kernel ...\n"
            )
            report = MODULE.analyze_failure_evidence(root)
        self.assertEqual(report["result"], "INCONCLUSIVE_NO_FATAL_SIGNATURE")
        self.assertFalse(report["bootanimation_verified"])
        self.assertFalse(report["homescreen_verified"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
