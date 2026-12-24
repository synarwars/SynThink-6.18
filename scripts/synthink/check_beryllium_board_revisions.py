#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Guard the five Beryllium SoC revision variants and their Linux 6.18 GCC binding."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

VARIANTS = {
    "p0-v2": ("qcom,gcc-sdm845-v2", "qcom,sdm845-v2.dtsi", "0x20000"),
    "p0-v2.1": ("qcom,gcc-sdm845-v2.1", "qcom,sdm845-v2.1.dtsi", "0x20001"),
    "p1-v2.1": ("qcom,gcc-sdm845-v2.1", "qcom,sdm845-v2.1.dtsi", "0x20001"),
    "p2-v2.1": ("qcom,gcc-sdm845-v2.1", "qcom,sdm845-v2.1.dtsi", "0x20001"),
    "mp-v2.1": ("qcom,gcc-sdm845-v2.1", "qcom,sdm845-v2.1.dtsi", "0x20001"),
}


def require(path: str, fragments: tuple[str, ...]) -> None:
    source = (ROOT / path).read_text(encoding="utf-8")
    missing = [item for item in fragments if item not in source]
    if missing:
        raise SystemExit(f"{path}: missing revision-port requirements: {missing}")


def main() -> int:
    gcc = "drivers/clk/qcom/gcc-sdm845.c"
    require(gcc, (
        '{ .compatible = "qcom,gcc-sdm845-v2", .data = &gcc_sdm845_desc },',
        '{ .compatible = "qcom,gcc-sdm845-v2.1", .data = &gcc_sdm845_desc },',
        '{ .compatible = "qcom,gcc-sdm845", .data = &gcc_sdm845_desc },',
    ))

    # The mainline QUPv3 RCG table already carries the same frequency steps
    # as the Beryllium downstream v2 table; do not copy obsolete rate_max
    # fields from 4.19 into Linux 6.18's changed clk_init_data API.
    require(gcc, tuple(
        f"F({rate}, " for rate in (
            "7372800", "14745600", "19200000", "29491200", "32000000",
            "48000000", "64000000", "80000000", "96000000", "100000000",
            "102400000", "112000000", "117964800", "120000000", "128000000",
        )
    ))
    require("arch/arm64/boot/dts/qcom/sdm845.dtsi", (
        "qcom,pdc-ranges = <0 480 94>, <94 609 15>, <115 630 7>;",
    ))
    require("drivers/iommu/arm/arm-smmu/arm-smmu.h", (
        "bool\t\t\t\tno_asid_retention;",
    ))
    require("drivers/iommu/arm/arm-smmu/arm-smmu.c", (
        'of_property_read_bool(dev->of_node, "qcom,no-asid-retention")',
        "ARM_SMMU_CB_S1_TLBIALL",
        "smmu->no_asid_retention",
    ))

    for variant, (gcc_compat, soc_include, msm_rev) in VARIANTS.items():
        name = f"sdm845-xiaomi-beryllium-{variant}-tianma.dts"
        require(f"arch/arm64/boot/dts/qcom/{name}", (
            f'compatible = "{gcc_compat}", "qcom,gcc-sdm845";',
            f"qcom,msm-id = <321 {msm_rev}>;",
            'compatible = "xiaomi,beryllium-tianma", "xiaomi,beryllium", "qcom,sdm845";',
        ))
        source = (ROOT / f"arch/arm64/boot/dts/qcom/{name}").read_text(encoding="utf-8")
        if variant == "p0-v2" and "qcom,no-asid-retention;" not in source:
            raise SystemExit("P0 v2 is missing its SDM845 v2 SMMU ASID-retention workaround")
        if variant != "p0-v2" and "qcom,no-asid-retention;" in source:
            raise SystemExit(f"{variant} incorrectly inherited the P0 v2-only SMMU workaround")
        print(f"PASS: {variant}: {soc_include}, {gcc_compat}, MSM revision {msm_rev}")

    print("PASS: Linux 6.18 GCC driver binds both vendor SDM845 v2/v2.1 compatible strings.")
    print("PASS: PDC ranges match the vendor v2 SoC include.")
    print("LIMIT: clock/pinctrl electrical behavior still requires device runtime evidence.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
