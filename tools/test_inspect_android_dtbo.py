#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Unit tests for the Android DTBO/FDT structural inspector."""

import struct
import tempfile
import unittest
from pathlib import Path

from inspect_android_dtbo import DtboError, inspect_dtbo

FDT_MAGIC = 0xD00DFEED
DT_TABLE_MAGIC = 0xD7B7AB1E


def make_dtbo(*, bad_magic=False, bad_fdt=False, overlap=False):
    fdt = struct.pack(">10I", FDT_MAGIC if not bad_fdt else 0, 40, 40, 40, 40, 17, 16, 0, 0, 0)
    entries_offset = 32
    dt_offset = 96
    dt_size = 40
    second_offset = dt_offset if overlap else dt_offset + dt_size
    second_fdt = fdt
    total = second_offset + dt_size
    header = struct.pack(">8I", 0 if bad_magic else DT_TABLE_MAGIC, total, 32, 32, 2,
                         entries_offset, 4096, 0)
    entry1 = struct.pack(">8I", dt_size, dt_offset, 60, 131072, 0, 0, 0, 0)
    entry2 = struct.pack(">8I", dt_size, second_offset, 69, 131073, 0, 0, 0, 0)
    payload = bytearray(total)
    payload[:32] = header
    payload[32:64] = entry1
    payload[64:96] = entry2
    payload[dt_offset:dt_offset + 40] = fdt
    if not overlap:
        payload[second_offset:second_offset + 40] = second_fdt
    return bytes(payload)


class DtboInspectorTests(unittest.TestCase):
    def with_image(self, data):
        temp = tempfile.TemporaryDirectory()
        path = Path(temp.name) / "dtbo.img"
        path.write_bytes(data)
        return temp, path

    def test_valid_dtbo_reports_each_embedded_fdt(self):
        temp, path = self.with_image(make_dtbo())
        self.addCleanup(temp.cleanup)
        report = inspect_dtbo(path)
        self.assertEqual(report["result"], "PASS")
        self.assertEqual(report["entry_count"], 2)
        self.assertEqual([entry["id"] for entry in report["entries"]], [60, 69])

    def test_rejects_bad_table_magic(self):
        temp, path = self.with_image(make_dtbo(bad_magic=True))
        self.addCleanup(temp.cleanup)
        with self.assertRaisesRegex(DtboError, "bad DT table magic"):
            inspect_dtbo(path)

    def test_rejects_bad_embedded_fdt_magic(self):
        temp, path = self.with_image(make_dtbo(bad_fdt=True))
        self.addCleanup(temp.cleanup)
        with self.assertRaisesRegex(DtboError, "embedded FDT magic"):
            inspect_dtbo(path)

    def test_rejects_overlapping_fdt_entries(self):
        temp, path = self.with_image(make_dtbo(overlap=True))
        self.addCleanup(temp.cleanup)
        with self.assertRaisesRegex(DtboError, "overlap"):
            inspect_dtbo(path)

    def test_rejects_truncated_header(self):
        temp, path = self.with_image(b"DTBO")
        self.addCleanup(temp.cleanup)
        with self.assertRaisesRegex(DtboError, "shorter than"):
            inspect_dtbo(path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
