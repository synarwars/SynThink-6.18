#!/usr/bin/env python3
"""Static compatibility audit for the pinned Qualcomm KGSL candidate.

This is deliberately not a compile or hardware-compatibility test. It prevents
an isolated source pin from being mistaken for an integrated driver.
"""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
KGSL = ROOT / "drivers/gpu/kgsl"
EXPECTED = "9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"FAIL: {message}")
    print(f"PASS: {message}")


def main() -> int:
    require(KGSL.is_dir(), "Qualcomm KGSL submodule is checked out")
    rev = subprocess.check_output(
        ["git", "-C", str(KGSL), "rev-parse", "HEAD"], text=True
    ).strip()
    require(rev == EXPECTED, f"KGSL source is pinned to {EXPECTED}")

    kconfig = (KGSL / "Kconfig").read_text()
    kbuild = (KGSL / "Kbuild").read_text()
    gpulist = (KGSL / "adreno-gpulist.h").read_text()
    profile = (KGSL / "config/gki_k2c.conf").read_text()
    gpu_makefile = (ROOT / "drivers/gpu/Makefile").read_text()
    device_config = (ROOT / "arch/arm64/configs/synthink_beryllium.config").read_text()
    common_dts = (ROOT / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi").read_text()

    require("config QCOM_KGSL" in kconfig, "candidate defines QCOM_KGSL")
    require("adreno_gpu_core_a630v2" in gpulist, "candidate contains Adreno A630v2 core")
    for fw in ("a630_sqe.fw", "a630_gmu.bin", "a630_zap.mdt"):
        require(f'"{fw}"' in gpulist, f"candidate requests {fw}")

    require("NVMEM_QCOM_QFPROM" in kconfig, "candidate declares QFPROM dependency")
    require("CONFIG_QCOM_KGSL_UPSTREAM" in profile, "candidate selects upstream compatibility stubs")
    require("$(TOP)/kernel_platform/common" in kbuild, "candidate Kbuild assumes external Qualcomm kernel-platform layout")
    require("CONFIG_QCOM_KGSL = m" in kbuild, "candidate Kbuild may force module mode outside Android/GVM builds")
    require('CONFIG_QCOM_ADRENO_DEFAULT_GOVERNOR = \\"simple_ondemand\\"' in profile,
            "generic GKI profile defaults to simple_ondemand")
    require("msm-adreno-tz" in profile, "candidate has an alternate msm-adreno-tz governor selection")

    in_tree_link = "obj-$(CONFIG_QCOM_KGSL)" in gpu_makefile
    require(not in_tree_link, "drivers/gpu/Makefile does not yet link KGSL in-tree")
    require("CONFIG_QCOM_KGSL" not in device_config, "Beryllium production config does not enable unported KGSL")
    require('firmware-name = "qcom/sdm845/beryllium/a630_zap.mbn"' in common_dts,
            "Beryllium DTS currently names the legacy a630_zap.mbn ZAP payload")

    print("\nBLOCKERS (intentional; do not mark this driver boot-ready):")
    print("- Kbuild is not yet adapted for Linux 6.18 in-tree integration.")
    print("- The generic candidate profile defaults to simple_ondemand; ROM reports msm-adreno-tz.")
    print("- DTS requests a630_zap.mbn while candidate requests a630_zap.mdt; reconcile firmware packaging.")
    print("- SDM845 OPP table and ROM-reported GPU frequency endpoints still require trusted voltage/bandwidth validation.")
    print("- KGSL/DRM MSM GPU-node ownership and Android vendor ioctl/sysfs ABI are not validated.")
    print("\nPASS: candidate source audit completed; no driver integration or hardware boot is implied.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
