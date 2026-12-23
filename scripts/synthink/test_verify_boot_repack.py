#!/usr/bin/env python3
import importlib.util
import struct
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("verify_boot_repack.py")
SPEC = importlib.util.spec_from_file_location("boot_repack", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def image(kernel=b"K" * 5000, ramdisk=b"R" * 1000, cmdline=b"console=ttyMSM0"):
    page = 2048
    header_size = MODULE.BOOT.LEGACY_HEADER_SIZES[2]
    data = bytearray(page)
    data[:8] = b"ANDROID!"
    struct.pack_into("<IIIIIIIIII", data, 8, len(kernel), 0x80008000,
                     len(ramdisk), 0x81000000, 0, 0, 0x80000100, page, 2, 0)
    data[64:64 + len(cmdline)] = cmdline
    data.extend(bytes(MODULE.BOOT.align(len(data), page) - len(data)))
    data.extend(kernel)
    data.extend(bytes(MODULE.BOOT.align(len(data), page) - len(data)))
    data.extend(ramdisk)
    data.extend(bytes(MODULE.BOOT.align(len(data), page) - len(data)))
    data.extend(b"D" * 256)
    struct.pack_into("<IQI", data, 1632, 0, 0, header_size)
    struct.pack_into("<Q", data, 1652, 0x83000000)
    return bytes(data)


class BootRepackTests(unittest.TestCase):
    def test_accepts_kernel_replacement_and_preserved_ramdisk(self):
        stock = image()
        candidate = image(kernel=b"N" * 6000)
        report = MODULE.verify_repack(stock, candidate, b"N" * 6000)
        self.assertEqual(report["result"], "PASS")
        self.assertTrue(report["ramdisk_unchanged"])
        self.assertFalse(report["flash_approval"])

    def test_rejects_ramdisk_change(self):
        with self.assertRaisesRegex(MODULE.RepackError, "ramdisk"):
            MODULE.verify_repack(image(), image(ramdisk=b"X" * 1000), b"K" * 5000)

    def test_rejects_cmdline_change(self):
        with self.assertRaisesRegex(MODULE.RepackError, "cmdline"):
            MODULE.verify_repack(image(), image(cmdline=b"console=ttyMSM1"), b"K" * 5000)

    def test_rejects_kernel_mismatch(self):
        with self.assertRaisesRegex(MODULE.RepackError, "kernel component"):
            MODULE.verify_repack(image(), image(kernel=b"N" * 5000), b"wrong")

    def test_rejects_invalid_boot_image(self):
        with self.assertRaises(MODULE.RepackError):
            MODULE.verify_repack(b"invalid", image(), b"K" * 5000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
