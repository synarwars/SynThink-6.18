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
    line_reads = []
    cursor = 0
    while True:
        cursor = init.find("intf->ops.get_line_count(intf)", cursor)
        if cursor < 0:
            break
        line_reads.append(cursor)
        cursor += 1
    mmu = init.find("_dpu_kms_mmu_init(dpu_kms)")
    require(rm >= 0 and len(line_reads) >= 3 and
            rm < line_reads[0] < line_reads[1] < stop < line_reads[2] < mmu,
            "resource/INTF creation, active-line proof, scanout stop and drain must precede display IOMMU attach")
    require("stable_samples >= 5" in init and "elapsed < 100" in init and "msleep(1)" in init,
            "SDM845 DPU v4 line counter must remain stable for five samples within 100 ms")
    helper = init[rm:mmu]
    first_status = helper.find("intf->ops.get_status")
    disable = helper.find("intf->ops.enable_timing(intf, 0)")
    poll_start = helper.find("for (elapsed = 0;")
    poll_end = helper.find("status = (struct dpu_hw_intf_status)", poll_start)
    last_status = helper.find("intf->ops.get_status", poll_end)
    require(0 <= first_status < disable < poll_start < poll_end < last_status,
            "status may identify active timing before disable and verify disabled after drain, never replace line-counter drain")
    require("get_status" not in helper[poll_start:poll_end],
            "do not poll get_status() as a frame-completion signal on SDM845 DPU v4")
    require("line_count_now == previous" in helper[:disable],
            "an enabled splash interface must prove its raw line counter is advancing before disable")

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

    # Mainline Linux 6.18 SDM845 DSI host uses six named clocks (not the
    # downstream SDE four-clock binding from Linux 5.4). Verify both the DSI
    # host and its 10nm PHY/PLL parents and the complete DPU-to-panel endpoint.
    soc_dts = (ROOT / "arch/arm64/boot/dts/qcom/sdm845.dtsi").read_text()
    dsi_start = soc_dts.find("mdss_dsi0: dsi@ae94000 {")
    dsi_end = soc_dts.find("mdss_dsi0_phy: phy@ae94400 {", dsi_start)
    require(dsi_start >= 0 and dsi_end > dsi_start, "cannot isolate SDM845 DSI0 host node")
    dsi0 = soc_dts[dsi_start:dsi_end]
    for clock_name in ('"byte"', '"byte_intf"', '"pixel"', '"core"', '"iface"', '"bus"'):
        require(clock_name in dsi0, f"SDM845 DSI0 required clock {clock_name} is absent")
    require("DISP_CC_MDSS_BYTE0_CLK" in dsi0 and "DISP_CC_MDSS_BYTE0_INTF_CLK" in dsi0 and
            "DISP_CC_MDSS_PCLK0_CLK" in dsi0 and "DISP_CC_MDSS_ESC0_CLK" in dsi0 and
            "DISP_CC_MDSS_AHB_CLK" in dsi0 and "DISP_CC_MDSS_AXI_CLK" in dsi0,
            "SDM845 DSI0 clock source list is incomplete")
    require("assigned-clock-parents = <&mdss_dsi0_phy DSI_BYTE_PLL_CLK>" in dsi0 and
            "<&mdss_dsi0_phy DSI_PIXEL_PLL_CLK>" in dsi0 and
            "phys = <&mdss_dsi0_phy>" in dsi0,
            "DSI0 byte/pixel PLL parents or PHY link are missing")
    phy_start = soc_dts.find("mdss_dsi0_phy: phy@ae94400 {")
    phy_end = soc_dts.find("mdss_dsi1:", phy_start)
    require(phy_start >= 0 and phy_end > phy_start, "cannot isolate SDM845 DSI0 10nm PHY")
    phy = soc_dts[phy_start:phy_end]
    require('compatible = "qcom,dsi-phy-10nm"' in phy and
            '"dsi_phy"' in phy and '"dsi_phy_lane"' in phy and '"dsi_pll"' in phy and
            '"iface", "ref"' in phy,
            "SDM845 DSI0 10nm PHY register/clock binding is incomplete")

    common_dts = (ROOT / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi").read_text()
    require('&mdss {\n\tstatus = "okay";' in common_dts and
            '&mdss_dsi0 {\n\tstatus = "okay";' in common_dts and
            '&mdss_dsi0_phy {\n\tstatus = "okay";' in common_dts,
            "Beryllium MDSS, DSI0 host and 10nm PHY must all be enabled")
    require("remote-endpoint = <&panel_in_0>;" in common_dts and
            "remote-endpoint = <&mdss_dsi0_out>;" in common_dts and
            "data-lanes = <0 1 2 3>;" in common_dts,
            "Beryllium DSI0-to-Tianma four-lane endpoint is incomplete")
    board_dts_dir = ROOT / "arch/arm64/boot/dts/qcom"
    for board_dts in (
        "sdm845-xiaomi-beryllium-p0-v2-tianma.dts",
        "sdm845-xiaomi-beryllium-p0-v2.1-tianma.dts",
        "sdm845-xiaomi-beryllium-p1-v2.1-tianma.dts",
        "sdm845-xiaomi-beryllium-p2-v2.1-tianma.dts",
        "sdm845-xiaomi-beryllium-mp-v2.1-tianma.dts",
    ):
        board_text = (board_dts_dir / board_dts).read_text()
        require('&display_panel {' in board_text and
                'compatible = "tianma,fhd-video", "novatek,nt36672a";' in board_text and
                'status = "okay";' in board_text,
                f"{board_dts} does not enable the expected Tianma NT36672A panel")
    panel_dts = (ROOT / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi").read_text()
    panel_driver = (ROOT / "drivers/gpu/drm/panel/panel-novatek-nt36672a.c").read_text()
    config = (ROOT / "arch/arm64/configs/synthink_beryllium.config").read_text()
    wled_driver = ROOT / "drivers/video/backlight/qcom-wled.c"
    require("CONFIG_DRM_FBDEV_EMULATION=y" in config and "CONFIG_FB=y" in config,
            "Android legacy framebuffer compatibility must be built in alongside DRM/KMS")
    require("CONFIG_BACKLIGHT_QCOM_WLED=y" in config and "CONFIG_REGULATOR_QCOM_SPMI=y" in config and
            "CONFIG_MFD_SPMI_PMIC=y" in config,
            "PMI8998 WLED backlight and Qualcomm SPMI regulator must be built in")
    require(wled_driver.is_file() and "config BACKLIGHT_QCOM_WLED" in (ROOT / "drivers/video/backlight/Kconfig").read_text(),
            "Qualcomm WLED backlight driver/Kconfig is missing")
    wled_start = panel_dts.find("&pmi8998_wled {")
    wled_end = panel_dts.find("\n};", wled_start)
    require("backlight = <&pmi8998_wled>;" in panel_dts and wled_start >= 0 and wled_end > wled_start and
            'status = "okay";' in panel_dts[wled_start:wled_end],
            "Tianma panel must be connected to an enabled PMI8998 WLED backlight")
    require("drm_panel_of_backlight(&pinfo->base)" in panel_driver and
            'devm_gpiod_get(dev, "reset", GPIOD_OUT_LOW)' in panel_driver,
            "NT36672A panel driver must acquire the DT backlight and reset GPIO")
    print("PASS: PMI8998 WLED backlight is built in, enabled in DT and acquired by the Tianma panel driver.")
    print("PASS: SDM845 DSI0 has all six Linux 6.18 clocks, assigned byte/pixel PLL parents and 10nm PHY.")
    print("PASS: all five Beryllium NVT board DTBs enable the connected Tianma NT36672A panel.")
    print("PASS: DPU resource handles and bootloader INTF scanout are quiesced before display IOMMU attach.")
    print("PASS: SDM845 DPU v4 path uses raw line-counter stability, not the v5+ status bit.")
    dispcc = (ROOT / "drivers/clk/qcom/dispcc-sdm845.c").read_text()
    mdp_start = dispcc.find("static struct clk_rcg2 disp_cc_mdss_mdp_clk_src")
    mdp_end = dispcc.find("/* Return the HW recalc rate", mdp_start)
    require(mdp_start >= 0 and mdp_end > mdp_start, "cannot isolate MDP root clock")
    mdp = dispcc[mdp_start:mdp_end]
    require("CLK_IS_CRITICAL" in mdp and "clk_rcg2_shared_no_init_park_ops" in mdp,
            "MDP root clock must retain bootloader rate and a live parent through clk_disable_unused()")
    rcg = (ROOT / "drivers/clk/qcom/clk-rcg2.c").read_text()
    require("clk_rcg2_shared_no_init_park_ops" in rcg and
            ".enable = clk_rcg2_shared_enable" in rcg and
            ".disable = clk_rcg2_shared_disable" in rcg,
            "shared RCG no-init ops changed; re-audit clock parent lifetime")
    clk_core = (ROOT / "drivers/clk/clk.c").read_text()
    require("if (core->enable_count)" in clk_core and "if (core->flags & CLK_IS_CRITICAL)" in clk_core,
            "clock core critical enable/disable-unused semantics changed; re-audit MDP clock hold")
    critical_init = clk_core.find("Enable CLK_IS_CRITICAL clocks")
    critical_end = clk_core.find("clk_core_reparent_orphans_nolock();", critical_init)
    require(critical_init >= 0 and critical_end > critical_init,
            "cannot locate common-clock critical-clock registration path")
    critical_block = clk_core[critical_init:critical_end]
    require("clk_core_prepare(core)" in critical_block and "clk_core_enable_lock(core)" in critical_block,
            "critical MDP RCG must acquire prepare/enable references, which also pin its selected parent")
    prepare_start = clk_core.find("static int clk_core_prepare(")
    prepare_end = clk_core.find("static int clk_core_prepare_lock(", prepare_start)
    enable_start = clk_core.find("static int clk_core_enable(")
    enable_end = clk_core.find("static int clk_core_enable_lock(", enable_start)
    prepare_fn = clk_core[prepare_start:prepare_end]
    enable_fn = clk_core[enable_start:enable_end]
    require("clk_core_prepare(core->parent)" in prepare_fn and "clk_core_enable(core->parent)" in enable_fn,
            "critical MDP RCG must hold both prepare and enable references on its selected parent")
    enabled_start = clk_core.find("static bool clk_core_is_enabled(")
    enabled_end = clk_core.find("\n}", enabled_start)
    enabled_fn = clk_core[enabled_start:enabled_end]
    require("if (!core->ops->is_enabled)" in enabled_fn and "return core->enable_count;" in enabled_fn,
            "no-is_enabled RCG must fall back to its critical software enable reference")
    unused_start = clk_core.find("static void __init clk_disable_unused_subtree(")
    unused_end = clk_core.find("static bool clk_ignore_unused", unused_start)
    unused_fn = clk_core[unused_start:unused_end]
    require(unused_fn.find("if (core->enable_count)") < unused_fn.find("if (clk_core_is_enabled(core))"),
            "clk_disable_unused_subtree must preserve the critical RCG and its parent reference")
    rcg_ops_start = rcg.find("const struct clk_ops clk_rcg2_shared_no_init_park_ops")
    rcg_ops_end = rcg.find("};", rcg_ops_start)
    require(rcg_ops_start >= 0 and rcg_ops_end > rcg_ops_start,
            "cannot isolate no-init-park shared RCG operations")
    rcg_ops = rcg[rcg_ops_start:rcg_ops_end]
    require(".is_enabled" not in rcg_ops and ".disable_unused" not in rcg_ops,
            "shared no-init-park RCG ops changed; re-audit critical software enable fallback")

    print("PASS: MDP root RCG keeps its bootloader rate and parent referenced through clk_disable_unused().")
    print("LIMIT: hardware clock/PLL/GDSC behavior still requires a physical Beryllium boot test.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
