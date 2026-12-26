#!/usr/bin/env python3
"""Static regression checks for the KGSL + DRM display ownership split.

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
        cls.kgsl = (ROOT / "drivers/gpu/msm/adreno.c").read_text()
        cls.kgsl_gmu = (ROOT / "drivers/gpu/msm/kgsl_gmu_core.c").read_text()
        cls.sdm845 = (ROOT / "arch/arm64/boot/dts/qcom/sdm845.dtsi").read_text()
        cls.beryllium = (ROOT / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi").read_text()
        cls.installer = (ROOT / "scripts/synthink/anykernel.sh").read_text()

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

    def test_kgsl_supports_standard_sdm845_adreno_and_gmu_bindings(self):
        self.assertIn('{ .compatible = "qcom,adreno-630.2", .data = &device_3d0 }', self.kgsl)
        self.assertIn('{ .compatible = "qcom,adreno", .data = &device_3d0 }', self.kgsl)
        self.assertIn('{ .compatible = "qcom,adreno-gmu-630.2", .data = &a6xx_gmu_driver }', self.kgsl_gmu)
        self.assertIn('{ .compatible = "qcom,adreno-gmu", .data = &a6xx_gmu_driver }', self.kgsl_gmu)
        self.assertIn('compatible = "qcom,adreno-630.2", "qcom,adreno", "qcom,kgsl-3d0";', self.sdm845)
        self.assertIn('compatible = "qcom,adreno-gmu-630.2", "qcom,adreno-gmu", "qcom,gpu-gmu";', self.sdm845)
        self.assertIn("qcom,gmu = <&gmu>;", self.sdm845)
        self.assertIn('"qcom,kgsl-smmu-v2"', self.sdm845)
        self.assertIn("gfx3d_user", self.sdm845)
        self.assertIn("iommus = <&adreno_smmu 0>;", self.sdm845)
        self.assertIn("&gpu {\n\tstatus = \"okay\";", self.beryllium)
        self.assertIn("qcom,chipid = <0x06030001>;", self.beryllium)
        self.assertIn("memory-region = <&gpu_mem>;", self.beryllium)
        self.assertIn('patch_cmdline "msm.skip_gpu" "msm.skip_gpu=1";', self.installer)

    def test_kgsl_legacy_binding_is_supported_for_reference_ports(self):
        self.assertIn('{ .compatible = "qcom,kgsl-3d0", .data = &device_3d0 }', self.kgsl)
        self.assertIn("static struct platform_driver adreno_platform_driver", self.kgsl)
        self.assertIn(".probe = adreno_probe", self.kgsl)

    def test_ak3_split_keeps_drm_display_and_kgsl_gpu_single_owner(self):
        self.assertIn("msm.skip_gpu=1", self.installer)
        self.assertIn("CONFIG_DRM_MSM=y", (ROOT / "arch/arm64/configs/synthink_beryllium.config").read_text())
        self.assertIn("CONFIG_DRM_FBDEV_EMULATION=y", (ROOT / "arch/arm64/configs/synthink_beryllium.config").read_text())
        self.assertIn("CONFIG_QCOM_KGSL=y", (ROOT / "arch/arm64/configs/synthink_beryllium.config").read_text())


if __name__ == "__main__":
    unittest.main()
