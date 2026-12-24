#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Fail closed if Beryllium bootloader display scanout reaches IOMMU attach."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"DISPLAY HANDOFF BLOCKED: {message}")


def main() -> int:
    kms = (ROOT / "drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c").read_text()
    start = kms.find("static int dpu_kms_hw_init(struct msm_kms *kms)\n{")
    end = kms.find("\nstatic int dpu_kms_init(", start)
    require(start >= 0 and end > start, "cannot isolate dpu_kms_hw_init()")
    init = kms[start:end]

    rm = init.find("dpu_rm_init(")
    stop = init.find("intf->ops.enable_timing(intf, 0)")
    line_read = init.find("intf->ops.get_line_count(intf)")
    mmu = init.find("_dpu_kms_mmu_init(dpu_kms)")
    require(rm >= 0 and stop > rm and line_read > stop and mmu > line_read,
            "resource/INTF creation and scanout quiescence must precede display IOMMU attach")
    require("stable_samples >= 5" in init and "elapsed < 100" in init and "msleep(1)" in init,
            "SDM845 DPU v4 line counter must remain stable for five samples within 100 ms")
    helper = init[stop:mmu]
    require("get_status" not in helper,
            "do not poll get_status() on SDM845 DPU v4; it reads back TIMING_ENGINE_EN")

    intf = (ROOT / "drivers/gpu/drm/msm/disp/dpu1/dpu_hw_intf.c").read_text()
    status_start = intf.find("static void dpu_hw_intf_get_status(")
    line_start = intf.find("static u32 dpu_hw_intf_get_line_count(")
    require(status_start >= 0 and line_start > status_start,
            "cannot locate DPU INTF status/line counter implementation")
    status = intf[status_start:line_start]
    line_end = intf.find("\n}", line_start)
    line = intf[line_start:line_end]
    require("core_major_ver >= 5" in status and "INTF_TIMING_ENGINE_EN" in status,
            "SDM845 core v4 status semantics changed; re-audit quiescence method")
    require("INTF_LINE_COUNT" in line and "DPU_REG_READ" in line,
            "get_line_count() must read the raw INTF_LINE_COUNT register")

    print("PASS: DPU resource handles and bootloader INTF scanout are quiesced before display IOMMU attach.")
    print("PASS: SDM845 DPU v4 path uses raw line-counter stability, not the v5+ status bit.")
    print("LIMIT: disp_cc_mdss_mdp_clk_src still needs a separately validated parent-lifetime fix.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
