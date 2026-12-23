#!/usr/bin/env python3
"""Static regression checks for the experimental KGSL + DRM display split.

These tests validate source wiring only. They do not prove that either driver
probes successfully on Beryllium hardware.
"""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]


class GpuDisplaySplitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.adreno = (ROOT / "drivers/gpu/drm/msm/adreno/adreno_device.c").read_text()
        cls.msm = (ROOT / "drivers/gpu/drm/msm/msm_drv.c").read_text()
        cls.kconfig = (ROOT / "drivers/gpu/drm/msm/Kconfig").read_text()
        cls.kgsl = (ROOT / "drivers/gpu/kgsl/adreno.c").read_text()

    def test_drm_gpu_skip_parameter_is_real_and_gates_probe_registration(self):
        self.assertIn("module_param(skip_gpu, bool, 0400);", self.adreno)
        self.assertIn("if (skip_gpu)\n\t\treturn false;", self.adreno)
        self.assertIn("void __init adreno_register(void)", self.adreno)
        self.assertIn("if (skip_gpu)\n\t\treturn;\n\n\tplatform_driver_register(&adreno_driver);", self.adreno)

    def test_display_master_keeps_mdp_components_when_gpu_is_skipped(self):
        add_mdp = self.msm.index("ret = add_mdp_components(master_dev, &match);")
        gpu_gate = self.msm.index("if (!msm_gpu_no_components()) {", add_mdp)
        add_gpu = self.msm.index("ret = add_gpu_components(master_dev, &match);", gpu_gate)
        self.assertLess(add_mdp, gpu_gate)
        self.assertLess(gpu_gate, add_gpu)
        self.assertIn("msm_mdp_register();", self.msm)
        self.assertIn("msm_dpu_register();", self.msm)
        self.assertIn("msm_dsi_register();", self.msm)

    def test_sdm845_display_blocks_remain_enabled_by_default(self):
        self.assertRegex(self.kconfig, r"config DRM_MSM_DPU[\s\S]*?default y")
        self.assertRegex(self.kconfig, r"config DRM_MSM_DSI[\s\S]*?default y")

    def test_kgsl_keeps_legacy_beryllium_gpu_node_match(self):
        self.assertIn('"qcom,kgsl-3d0"', self.kgsl)
        self.assertIn("static struct platform_driver adreno_platform_driver", self.kgsl)
        self.assertIn(".probe = adreno_probe", self.kgsl)


if __name__ == "__main__":
    unittest.main()
