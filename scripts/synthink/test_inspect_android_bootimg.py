#!/usr/bin/env python3
import importlib.util
import struct
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("inspect_android_bootimg.py")
SPEC = importlib.util.spec_from_file_location("bootimg_inspector", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def legacy_image(version, kernel=b"K" * 5000, ramdisk=b"R" * 1000):
    page = 2048
    header_size = MODULE.LEGACY_HEADER_SIZES[version]
    image = bytearray(page)
    image[:8] = b"ANDROID!"
    struct.pack_into("<IIIIIIIIII", image, 8,
                     len(kernel), 0x80008000, len(ramdisk), 0x81000000,
                     0, 0, 0x80000100, page, version, 0)
    image.extend(b"\0" * (MODULE.align(len(image), page) - len(image)))
    image.extend(kernel)
    image.extend(b"\0" * (MODULE.align(len(image), page) - len(image)))
    image.extend(ramdisk)
    image.extend(b"\0" * (MODULE.align(len(image), page) - len(image)))
    if version >= 1:
        struct.pack_into("<IQI", image, 1632, 0, 0, header_size)
    if version == 2:
        struct.pack_into("<IQ", image, 1648, 0, 0)
    return bytes(image)


def modern_image(version, kernel=b"K" * 5000, ramdisk=b"R" * 1000):
    header_size = MODULE.MODERN_HEADER_SIZES[version]
    image = bytearray(4096)
    image[:8] = b"ANDROID!"
    struct.pack_into("<IIII", image, 8, len(kernel), len(ramdisk), 0, header_size)
    struct.pack_into("<I", image, 40, version)
    image.extend(kernel)
    image.extend(b"\0" * (MODULE.align(len(image), 4096) - len(image)))
    image.extend(ramdisk)
    image.extend(b"\0" * (MODULE.align(len(image), 4096) - len(image)))
    if version == 4:
        struct.pack_into("<I", image, 1580, 0)
    return bytes(image)


class BootImageInspectorTests(unittest.TestCase):
    def test_legacy_versions(self):
        for version in (0, 1, 2):
            with self.subTest(version=version):
                report = MODULE.inspect_image(legacy_image(version))
                self.assertEqual(report["header_version"], version)
                self.assertEqual(report["components"]["kernel"]["offset"], 2048)
                self.assertEqual(report["components"]["ramdisk"]["offset"], 8192)

    def test_modern_versions(self):
        for version in (3, 4):
            with self.subTest(version=version):
                report = MODULE.inspect_image(modern_image(version))
                self.assertEqual(report["header_version"], version)
                self.assertEqual(report["components"]["kernel"]["offset"], 4096)
                self.assertEqual(report["components"]["ramdisk"]["offset"], 12288)

    def test_reports_kernel_and_ramdisk_payload_formats(self):
        image = legacy_image(
            0,
            kernel=b"\\x1f\\x8b" + b"K" * 100,
            ramdisk=b"070701" + b"R" * 100,
        )
        report = MODULE.inspect_image(image)
        self.assertEqual(report["payload_formats"]["kernel"], "gzip")
        self.assertEqual(report["payload_formats"]["ramdisk"], "cpio-newc")

    def test_decodes_packed_os_version(self):
        packed = (13 << 25) | (2 << 18) | (1 << 11) | (26 << 4) | 12
        decoded = MODULE.decode_os_version(packed)
        self.assertEqual(
            (decoded["major"], decoded["minor"], decoded["patch"],
             decoded["year"], decoded["month"]),
            (13, 2, 1, 2026, 12),
        )

    def test_rejects_bad_magic(self):
        with self.assertRaises(MODULE.BootImageError):
            MODULE.inspect_image(b"NOTBOOT!" + bytes(4096))

    def test_rejects_truncated_image(self):
        with self.assertRaises(MODULE.BootImageError):
            MODULE.inspect_image(b"ANDROID!" + bytes(40))

    def test_rejects_invalid_page_size(self):
        image = bytearray(4096)
        image[:8] = b"ANDROID!"
        struct.pack_into("<I", image, 36, 3000)
        with self.assertRaises(MODULE.BootImageError):
            MODULE.inspect_image(bytes(image))

    def test_rejects_component_overrun(self):
        image = bytearray(4096)
        image[:8] = b"ANDROID!"
        struct.pack_into("<II", image, 8, 0xFFFFFFFF, 0)
        struct.pack_into("<I", image, 36, 2048)
        with self.assertRaises(MODULE.BootImageError):
            MODULE.inspect_image(bytes(image))

    def test_rejects_recovery_dtbo_overlap(self):
        image = bytearray(legacy_image(1))
        struct.pack_into("<IQ", image, 1632, 512, 2048)
        with self.assertRaisesRegex(MODULE.BootImageError, "overlaps"):
            MODULE.inspect_image(bytes(image))

    def test_rejects_unaligned_recovery_dtbo(self):
        image = bytearray(legacy_image(1))
        struct.pack_into("<IQ", image, 1632, 512, 4097)
        with self.assertRaisesRegex(MODULE.BootImageError, "page-aligned"):
            MODULE.inspect_image(bytes(image))

    def test_rejects_v2_dtb_overrun(self):
        image = bytearray(legacy_image(2))
        struct.pack_into("<Q", image, 1648, 0xFFFFFFFF)
        with self.assertRaisesRegex(MODULE.BootImageError, "dtb"):
            MODULE.inspect_image(bytes(image))


if __name__ == "__main__":
    unittest.main(verbosity=2)
