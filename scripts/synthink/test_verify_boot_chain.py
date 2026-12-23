#!/usr/bin/env python3
import importlib.util
import struct
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).parent
for name in ("inspect_android_bootimg", "inspect_vendor_bootimg",
             "inspect_dtbo", "verify_boot_chain"):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
CHAIN = sys.modules["verify_boot_chain"]


def make_bootconfig(text):
    data = text.encode()
    checksum = sum(data) & 0xffffffff
    return data + struct.pack("<II", len(data), checksum) + CHAIN.BOOTCONFIG_MAGIC


class BootconfigTests(unittest.TestCase):
    def test_accepts_valid_linux_bootconfig_footer(self):
        parsed = CHAIN.parse_bootconfig(make_bootconfig('msm.skip_gpu = "1"\n'))
        self.assertTrue(parsed["present"])
        self.assertEqual(parsed["assignments"], [("msm.skip_gpu", "1")])

    def test_rejects_missing_footer(self):
        with self.assertRaisesRegex(CHAIN.BootChainError, "footer"):
            CHAIN.parse_bootconfig(b"msm.skip_gpu=1\n")

    def test_rejects_wrong_payload_size(self):
        blob = bytearray(make_bootconfig("msm.skip_gpu=1\n"))
        struct.pack_into("<I", blob, len(blob) - 20, 1)
        with self.assertRaisesRegex(CHAIN.BootChainError, "size"):
            CHAIN.parse_bootconfig(bytes(blob))

    def test_rejects_bad_checksum(self):
        blob = bytearray(make_bootconfig("msm.skip_gpu=1\n"))
        struct.pack_into("<I", blob, len(blob) - 16, 0)
        with self.assertRaisesRegex(CHAIN.BootChainError, "checksum"):
            CHAIN.parse_bootconfig(bytes(blob))


if __name__ == "__main__":
    unittest.main(verbosity=2)
