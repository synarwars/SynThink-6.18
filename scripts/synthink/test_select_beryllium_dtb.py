#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Exercise the recovery-time Beryllium DTB selector with all five IDs."""

import struct
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SELECTOR = ROOT / "scripts/synthink/select_beryllium_dtb.sh"
CASES = (
    (60, 131072, "beryllium-p0-v2-tianma.dtb"),
    (60, 131073, "beryllium-p0-v2.1-tianma.dtb"),
    (61, 131073, "beryllium-p1-v2.1-tianma.dtb"),
    (62, 131073, "beryllium-p2-v2.1-tianma.dtb"),
    (69, 131073, "beryllium-mp-v2.1-tianma.dtb"),
)


class BerylliumDtbSelectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.dt = self.root / "proc" / "device-tree"
        self.payload = self.root / "payload"
        (self.payload / "dtbs").mkdir(parents=True)
        self.kernel = b"FAKE-GZIP-KERNEL-PAYLOAD"
        (self.payload / "Image.gz").write_bytes(self.kernel)
        for _, _, name in CASES:
            (self.payload / "dtbs" / name).write_bytes(("FDT:" + name).encode())

    def tearDown(self):
        self.tmp.cleanup()

    def set_identity(self, board, revision):
        self.dt.mkdir(parents=True, exist_ok=True)
        (self.dt / "qcom,board-id").write_bytes(struct.pack(">II", board, 0))
        (self.dt / "qcom,msm-id").write_bytes(struct.pack(">II", 321, revision))

    def run_selector(self, output):
        return subprocess.run(
            ["sh", str(SELECTOR), str(self.dt), str(self.payload), str(output)],
            text=True, capture_output=True, check=False,
        )

    def test_all_five_board_ids_select_exactly_one_matching_dtb(self):
        for board, revision, name in CASES:
            with self.subTest(board=board, revision=revision):
                self.set_identity(board, revision)
                output = self.root / f"{board}-{revision}.Image.gz-dtb"
                result = self.run_selector(output)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"SELECTED_DTB={name}", result.stdout)
                self.assertEqual(
                    output.read_bytes(),
                    self.kernel + (self.payload / "dtbs" / name).read_bytes(),
                )

    def test_known_legacy_recovery_identity_selects_mp_v21_from_model(self):
        self.dt.mkdir(parents=True, exist_ok=True)
        (self.dt / "qcom,board-id").write_bytes(struct.pack(">II", 0x45000000, 0))
        (self.dt / "qcom,msm-id").write_bytes(struct.pack(">II", 0x41000000, 0x01000000))
        (self.dt / "model").write_bytes(b"Xiaomi Technologies, Inc. Beryllium MP v2.1\\0")
        output = self.root / "legacy-mp.Image.gz-dtb"
        result = self.run_selector(output)
        self.assertEqual(result.returncode, 0, result.stderr)
        name = "beryllium-mp-v2.1-tianma.dtb"
        self.assertIn(f"SELECTED_DTB={name}", result.stdout)
        self.assertEqual(output.read_bytes(), self.kernel + (self.payload / "dtbs" / name).read_bytes())

    def test_unknown_identity_fails_closed_without_output(self):
        self.set_identity(99, 131073)
        output = self.root / "unknown.Image.gz-dtb"
        result = self.run_selector(output)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("refusing to guess", result.stderr)
        self.assertFalse(output.exists())

    def test_missing_recovery_identity_fails_closed(self):
        output = self.root / "missing.Image.gz-dtb"
        result = self.run_selector(output)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(output.exists())

    def test_missing_selected_dtb_fails_closed(self):
        self.set_identity(69, 131073)
        (self.payload / "dtbs" / CASES[-1][2]).unlink()
        output = self.root / "missing-dtb.Image.gz-dtb"
        result = self.run_selector(output)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
