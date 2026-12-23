#!/usr/bin/env python3
"""Regression tests for the read-only recovery pstore collector."""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("collect_recovery_failure_evidence.sh")


class RecoveryCollectorTests(unittest.TestCase):
    def _run_collector(self, root: Path, pstore_files: dict[str, str]):
        fakebin = root / "fakebin"
        fakebin.mkdir()
        id_cmd = fakebin / "id"
        id_cmd.write_text("#!/bin/sh\necho 0\n", encoding="utf-8")
        id_cmd.chmod(0o755)

        pstore = root / "fake-pstore"
        pstore.mkdir()
        for name, body in pstore_files.items():
            (pstore / name).write_text(body, encoding="utf-8")

        output = root / "capture"
        env = os.environ.copy()
        env["PATH"] = f"{fakebin}:/usr/bin:/bin"
        env["PSTORE_PATH"] = str(pstore)
        result = subprocess.run(
            ["/bin/sh", str(SCRIPT), str(output)],
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=15,
            check=False,
        )
        return result, output

    def test_copies_only_nonempty_previous_boot_pstore_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, output = self._run_collector(
                Path(tmp),
                {
                    "console-ramoops-0": "Kernel panic - not syncing: test\n",
                    "dmesg-ramoops-0": "Linux version 6.18.70\n",
                    "console-ramoops-empty": "",
                    "unrelated-file": "not selected\n",
                },
            )
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual(
                sorted(p.name for p in (output / "pstore").iterdir()),
                ["console-ramoops-0", "dmesg-ramoops-0"],
            )
            self.assertTrue((output / "context.txt").is_file())
            self.assertTrue((output / "recovery-dmesg.txt").is_file())
            self.assertTrue((output / "partition-map.txt").is_file())

    def test_missing_pstore_globs_do_not_abort_android_shell(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, output = self._run_collector(Path(tmp), {})
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual(list((output / "pstore").iterdir()), [])
            self.assertIn("no previous-boot", result.stdout.lower())

    def test_recovery_dmesg_is_not_copied_into_previous_boot_pstore(self):
        with tempfile.TemporaryDirectory() as tmp:
            result, output = self._run_collector(Path(tmp), {})
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertFalse((output / "pstore/recovery-dmesg.txt").exists())
            self.assertTrue((output / "recovery-dmesg.txt").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
