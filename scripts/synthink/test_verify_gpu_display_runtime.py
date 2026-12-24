#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("verify_gpu_display_runtime.py")
SPEC = importlib.util.spec_from_file_location("gpu_display_runtime", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def fixture():
    return {
        "gpu.txt": (
            "kgsl_device_node=present\n"
            "kgsl_sysfs_device=present\n"
            "kgsl_bound_driver=kgsl-3d0\n"
            "drm_card0=present\n"
        ),
        "display-stack.txt": (
            "hwcomposer.sdm845.so\n"
            "gralloc.sdm845.so\n"
            "libEGL_adreno.so\n"
            "libgsl.so\n"
            "a630_gmu.bin\n"
            "a630_sqe.fw\n"
            "a630_zap.mdt\n"
        ),
        "dmesg.txt": "Linux version 6.18.70-SynThink\n",
    }


class GpuDisplayRuntimeTests(unittest.TestCase):
    def test_accepts_complete_kgsl_hwc_and_firmware_evidence(self):
        with __import__("tempfile").TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, content in fixture().items():
                (root / name).write_text(content, encoding="utf-8")
            result = MODULE.verify_gpu_display_runtime(root)
        self.assertEqual(result["result"], "PASS")

    def test_rejects_missing_kgsl_device_node(self):
        with __import__("tempfile").TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = fixture()
            data["gpu.txt"] = data["gpu.txt"].replace("kgsl_device_node=present\n", "")
            for name, content in data.items():
                (root / name).write_text(content, encoding="utf-8")
            with self.assertRaisesRegex(MODULE.RuntimeGpuError, "kgsl_device_node=present"):
                MODULE.verify_gpu_display_runtime(root)

    def test_rejects_missing_adreno_zap_firmware(self):
        with __import__("tempfile").TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = fixture()
            data["display-stack.txt"] = data["display-stack.txt"].replace("a630_zap.mdt\n", "")
            for name, content in data.items():
                (root / name).write_text(content, encoding="utf-8")
            with self.assertRaisesRegex(MODULE.RuntimeGpuError, "ZAP firmware"):
                MODULE.verify_gpu_display_runtime(root)

    def test_rejects_missing_vendor_hwc(self):
        with __import__("tempfile").TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = fixture()
            data["display-stack.txt"] = data["display-stack.txt"].replace("hwcomposer.sdm845.so\n", "")
            for name, content in data.items():
                (root / name).write_text(content, encoding="utf-8")
            with self.assertRaisesRegex(MODULE.RuntimeGpuError, "HWC/composer"):
                MODULE.verify_gpu_display_runtime(root)


if __name__ == "__main__":
    unittest.main(verbosity=2)
