#!/usr/bin/env python3
import importlib.util
import struct
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("inspect_dtbo.py")
SPEC = importlib.util.spec_from_file_location("dtbo_inspector", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def make_dtbo(version=0, corrupt=None):
    entry_size = MODULE.ENTRY_SIZES[version]
    page = 2048
    count = 1
    entries_offset = 32
    blob_offset = page
    blob_size = 64
    total = blob_offset + blob_size
    image = bytearray(total)
    struct.pack_into(">8I", image, 0, MODULE.DTBO_MAGIC, total, 32,
                     entry_size, count, entries_offset, page, version)
    if version == 0:
        words = [blob_size, blob_offset, 0x1234, 2, 0, 0, 0, 0]
    elif version == 1:
        words = [blob_size, blob_offset, 0x1234, 2, 0, 0, 0, 0]
    else:
        words = [blob_size, blob_offset, 0x1234, 2, 0] + [0] * 11
    struct.pack_into(">" + "I" * len(words), image, entries_offset, *words)
    struct.pack_into(">10I", image, blob_offset, MODULE.FDT_MAGIC, blob_size,
                     0, 0, 0, 0, 0, 0, 0, 0)
    if corrupt == "overlap":
        struct.pack_into(">I", image, entries_offset + 4, 32)
    elif corrupt == "unaligned":
        image.extend(bytes(page))
        struct.pack_into(">I", image, 4, len(image))
        struct.pack_into(">I", image, entries_offset + 4, blob_offset + 1)
    elif corrupt == "bad_fdt_size":
        struct.pack_into(">I", image, blob_offset + 4, 0xFFFFFFFF)
    return bytes(image)


class DtboInspectorTests(unittest.TestCase):
    def test_supported_versions(self):
        for version in (0, 1, 2):
            with self.subTest(version=version):
                report = MODULE.inspect_dtbo(make_dtbo(version))
                self.assertEqual(report["version"], version)
                self.assertEqual(report["entry_count"], 1)
                self.assertEqual(report["entries"][0]["id"], 0x1234)
                self.assertEqual(report["entries"][0]["fdt"]["totalsize"], 64)

    def test_rejects_bad_magic(self):
        with self.assertRaises(MODULE.DtboError):
            MODULE.inspect_dtbo(b"BADMAGIC" + bytes(128))

    def test_rejects_truncated_entry_table(self):
        image = bytearray(make_dtbo())
        struct.pack_into(">I", image, 16, 100)
        with self.assertRaisesRegex(MODULE.DtboError, "entry table"):
            MODULE.inspect_dtbo(bytes(image))

    def test_rejects_metadata_overlap(self):
        with self.assertRaisesRegex(MODULE.DtboError, "overlaps DTBO"):
            MODULE.inspect_dtbo(make_dtbo(corrupt="overlap"))

    def test_rejects_unaligned_entry(self):
        with self.assertRaisesRegex(MODULE.DtboError, "page-aligned"):
            MODULE.inspect_dtbo(make_dtbo(corrupt="unaligned"))

    def test_rejects_invalid_fdt_size(self):
        with self.assertRaisesRegex(MODULE.DtboError, "FDT totalsize"):
            MODULE.inspect_dtbo(make_dtbo(corrupt="bad_fdt_size"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
