#!/usr/bin/env python3
import importlib.util
import struct
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("inspect_vendor_bootimg.py")
SPEC = importlib.util.spec_from_file_location("vendor_boot_inspector", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def make_image(version=3, page=4096, ramdisk=b"R" * 1000, dtb=b"D" * 512,
               table_entries=None, bootconfig=b""):
    header_size = MODULE.HEADER_SIZES[version]
    table_entries = table_entries or []
    entry_size = MODULE.V4_RAMDISK_ENTRY_MIN_SIZE
    table = bytearray()
    for item in table_entries:
        name = item.get("name", "platform").encode()[:32]
        name = name + bytes(32 - len(name))
        table.extend(struct.pack("<III", item["size"], item["offset"], item.get("type", 1)))
        table.extend(name)
        table.extend(struct.pack("<16I", *([0] * 16)))
    image = bytearray(page)
    image[:8] = b"VNDRBOOT"
    struct.pack_into("<IIIII", image, 8, version, page, 0x80008000,
                     0x81000000, len(ramdisk))
    struct.pack_into("<I", image, 2076, 0x80000100)
    struct.pack_into("<I", image, 2096, header_size)
    struct.pack_into("<I", image, 2100, len(dtb))
    struct.pack_into("<Q", image, 2104, 0x90000000)
    if version == 4:
        struct.pack_into("<IIII", image, 2112, len(table),
                         len(table_entries), entry_size if table_entries else 0,
                         len(bootconfig))
    image.extend(ramdisk)
    image.extend(bytes(MODULE.align(len(image), page) - len(image)))
    image.extend(dtb)
    image.extend(bytes(MODULE.align(len(image), page) - len(image)))
    if version == 4:
        image.extend(table)
        image.extend(bytes(MODULE.align(len(image), page) - len(image)))
        image.extend(bootconfig)
    return bytes(image)


class VendorBootInspectorTests(unittest.TestCase):
    def test_v3_layout(self):
        report = MODULE.inspect_image(make_image(3))
        self.assertEqual(report["header_version"], 3)
        self.assertEqual(report["components"]["vendor_ramdisk"]["offset"], 4096)
        self.assertEqual(report["components"]["dtb"]["offset"], 8192)

    def test_v4_table_and_bootconfig(self):
        report = MODULE.inspect_image(make_image(
            4, table_entries=[{"size": 500, "offset": 0, "name": "beryllium"}],
            bootconfig=b"androidboot.test=1"
        ))
        self.assertEqual(report["header_version"], 4)
        self.assertEqual(report["ramdisk_table"][0]["name"], "beryllium")
        self.assertEqual(report["components"]["bootconfig"]["size"], 18)

    def test_rejects_bad_magic(self):
        with self.assertRaises(MODULE.VendorBootError):
            MODULE.inspect_image(b"BADMAGIC" + bytes(4096))

    def test_rejects_invalid_page_size(self):
        image = bytearray(make_image(3))
        struct.pack_into("<I", image, 12, 3000)
        with self.assertRaises(MODULE.VendorBootError):
            MODULE.inspect_image(bytes(image))

    def test_rejects_short_table_entry_size(self):
        image = bytearray(make_image(4, table_entries=[{"size": 10, "offset": 0}]))
        struct.pack_into("<I", image, 2120, 16)
        with self.assertRaisesRegex(MODULE.VendorBootError, "smaller"):
            MODULE.inspect_image(bytes(image))

    def test_rejects_table_entry_outside_ramdisk(self):
        image = bytearray(make_image(4, table_entries=[{"size": 500, "offset": 900}]))
        with self.assertRaisesRegex(MODULE.VendorBootError, "exceeds"):
            MODULE.inspect_image(bytes(image))

    def test_rejects_overlapping_ramdisk_table_entries(self):
        image = make_image(4, table_entries=[
            {"size": 400, "offset": 100, "name": "platform"},
            {"size": 300, "offset": 400, "name": "recovery"},
        ])
        with self.assertRaisesRegex(MODULE.VendorBootError, "overlaps"):
            MODULE.inspect_image(image)

    def test_rejects_component_overrun(self):
        image = bytearray(make_image(3))
        struct.pack_into("<I", image, 2100, 0xFFFFFFFF)
        with self.assertRaisesRegex(MODULE.VendorBootError, "dtb"):
            MODULE.inspect_image(bytes(image))


if __name__ == "__main__":
    unittest.main(verbosity=2)
