#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Guard the five Beryllium SoC revisions, root compatibles and GCC bindings."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

VARIANTS = {
    "p0-v2": ("qcom,gcc-sdm845-v2", "sdm845-v2.dtsi", 60, "0x20000"),
    "p0-v2.1": ("qcom,gcc-sdm845-v2.1", "sdm845-v2.1.dtsi", 60, "0x20001"),
    "p1-v2.1": ("qcom,gcc-sdm845-v2.1", "sdm845-v2.1.dtsi", 61, "0x20001"),
    "p2-v2.1": ("qcom,gcc-sdm845-v2.1", "sdm845-v2.1.dtsi", 62, "0x20001"),
    "mp-v2.1": ("qcom,gcc-sdm845-v2.1", "sdm845-v2.1.dtsi", 69, "0x20001"),
}

ROOT_COMPAT = {
    "tianma": '"xiaomi,beryllium-tianma", "xiaomi,beryllium", "qcom,sdm845-mtp", "qcom,sdm845", "qcom,mtp";',
    "ebbg": '"xiaomi,beryllium-ebbg", "xiaomi,beryllium", "qcom,sdm845-mtp", "qcom,sdm845", "qcom,mtp";',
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

    for variant, (gcc_compat, soc_include, board_id, msm_rev) in VARIANTS.items():
        nvt_name = f"sdm845-xiaomi-beryllium-{variant}-tianma.dts"
        fts_variant = variant.replace(".", "-")
        fts_name = f"sdm845-xiaomi-beryllium-{fts_variant}-ebbg.dts"
        for name, panel, panel_compat in (
            (nvt_name, "tianma", "tianma,fhd-video"),
            (fts_name, "ebbg", "ebbg,ft8719"),
        ):
            path = f"arch/arm64/boot/dts/qcom/{name}"
            require(path, (
                f'compatible = "{gcc_compat}", "qcom,gcc-sdm845";',
                f"qcom,board-id = <{board_id} 0>;",
                f"qcom,msm-id = <321 {msm_rev}>;",
                f"compatible = {ROOT_COMPAT[panel]}",
                f'compatible = "{panel_compat}"',
            ))

        source = (ROOT / f"arch/arm64/boot/dts/qcom/{nvt_name}").read_text(encoding="utf-8")
        if variant == "p0-v2" and "qcom,no-asid-retention;" not in source:
            raise SystemExit("P0 v2 is missing its SDM845 v2 SMMU ASID-retention workaround")
        if variant != "p0-v2" and "qcom,no-asid-retention;" in source:
            raise SystemExit(f"{variant} incorrectly inherited the P0 v2-only SMMU workaround")
        print(f"PASS: {variant}: board {board_id}, {soc_include}, {gcc_compat}; NVT + FTS roots preserve stock SDM845 MTP compatibles and match the exact 5.4 MSM ID tuple")

    common = "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi"
    require(common, (
        'interconnect-names = "gpu_icc_path";',
        "qcom,initial-pwrlevel = <5>;",
        "qcom,bus-table-ddr = <0>, <390625>, <585937>, <781250>,",
        "<7046875>;",
        'compatible = "qcom,gpu-pwrlevels";',
        "qcom,gpu-freq = <710000000>;",
        "qcom,level = <RPMH_REGULATOR_LEVEL_TURBO_L1>;",
        "qcom,gpu-freq = <257000000>;",
    ))
    require("arch/arm64/boot/dts/qcom/sdm845.dtsi", (
        "#include <dt-bindings/power/qcom-rpmpd.h>",
    ))
    require("include/dt-bindings/power/qcom-rpmpd.h", (
        "#include <dt-bindings/regulator/qcom,rpmh-regulator.h>",
    ))
    print("PASS: KGSL A630 has its required power-level, DDR bus table and gpu_icc_path bindings.")

    print("PASS: Linux 6.18 GCC driver binds both vendor SDM845 v2/v2.1 compatible strings.")
    print("PASS: PDC ranges match the vendor v2 SoC include.")
    print("LIMIT: clock/pinctrl electrical behavior still requires device runtime evidence.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
