#!/usr/bin/env python3
import importlib.util
import struct
import unittest
from pathlib import Path

HERE = Path(__file__).parent
for name in ("inspect_android_bootimg", "verify_boot_cmdline"):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[name] = module
    spec.loader.exec_module(module)
BOOT = sys.modules["inspect_android_bootimg"]
VERIFY = sys.modules["verify_boot_cmdline"]


def image_with_cmdline(cmdline: str) -> bytes:
    data = bytearray(4096)
    data[:8] = b"ANDROID!"
    struct.pack_into("<IIII", data, 8, 1, 0, 0, BOOT.MODERN_HEADER_SIZES[3])
    struct.pack_into("<I", data, 40, 3)
    encoded = cmdline.encode()
    data[44:44 + len(encoded)] = encoded
    data.extend(b"\0" * 4096)
    data.extend(b"K")
    return bytes(data)


class BootCmdlineTests(unittest.TestCase):
    def test_accepts_single_required_gpu_split_token(self):
        result = VERIFY.verify_cmdline(image_with_cmdline("console=ttyMSM0 msm.skip_gpu=1"), "msm.skip_gpu=1")
        self.assertEqual(result["verified_token"], "msm.skip_gpu=1")

    def test_rejects_missing_token(self):
        with self.assertRaisesRegex(BOOT.BootImageError, "expected exactly one"):
            VERIFY.verify_cmdline(image_with_cmdline("console=ttyMSM0"), "msm.skip_gpu=1")

    def test_rejects_conflicting_value(self):
        with self.assertRaisesRegex(BOOT.BootImageError, "expected exactly one"):
            VERIFY.verify_cmdline(image_with_cmdline("msm.skip_gpu=0"), "msm.skip_gpu=1")

    def test_rejects_duplicate_token(self):
        with self.assertRaisesRegex(BOOT.BootImageError, "expected exactly one"):
            VERIFY.verify_cmdline(image_with_cmdline("msm.skip_gpu=1 msm.skip_gpu=1"), "msm.skip_gpu=1")


    def test_accepts_legacy_v0_v1_v2_cmdline_layouts(self):
        for version, header_size in ((0, 1632), (1, 1648), (2, 1660)):
            with self.subTest(version=version):
                data = bytearray(4096)
                data[:8] = b"ANDROID!"
                struct.pack_into("<I", data, 8, 1)  # kernel_size
                struct.pack_into("<I", data, 36, 2048)  # page_size
                struct.pack_into("<I", data, 40, version)
                data[64:64 + len(b"console=ttyMSM0")] = b"console=ttyMSM0"
                extra = b"msm.skip_gpu=1"
                data[608:608 + len(extra)] = extra
                if version >= 1:
                    struct.pack_into("<I", data, 1644, header_size)
                if version == 2:
                    struct.pack_into("<Q", data, 1652, 0)
                data[2048] = 0x4b
                result = VERIFY.verify_cmdline(bytes(data), "msm.skip_gpu=1")
                self.assertEqual(result["header_version"], version)
                self.assertIn("msm.skip_gpu=1", result["cmdline"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
