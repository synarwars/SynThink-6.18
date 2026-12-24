#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Compare Linux 6.18 Beryllium bring-up against both proven SynThink 5.4 lineages."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path

V1_PANEL = "arch/arm64/boot/dts/xiaomi/beryllium/display/dsi-panel-tianma-fhd-nt36672a-video.dtsi"
V1_BOARD = "arch/arm64/boot/dts/xiaomi/beryllium/beryllium-p0.dtsi"
V1_CLOCKS = "arch/arm64/boot/dts/xiaomi/common/xiaomi-common-sde-display.dtsi"
V1_PINCTRL = "arch/arm64/boot/dts/xiaomi/beryllium/beryllium-p0-pinctrl.dtsi"
PANEL_NAME = "dsi-panel-tianma-fhd-nt36672a-video.dtsi"
BOARD_NAME = "beryllium-p0.dtsi"
CLOCKS_NAME = "xiaomi-common-sde-display.dtsi"
PINCTRL_NAME = "beryllium-p0-pinctrl.dtsi"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_file(root: Path, rel: str) -> str:
    path = root / rel
    if not path.is_file():
        raise FileNotFoundError(f"missing reference file: {path}")
    return path.read_text(encoding="utf-8", errors="replace")


def zip_member(archive: zipfile.ZipFile, suffix: str) -> str:
    matches = [name for name in archive.namelist()
               if name.endswith(suffix) and not name.endswith("/")]
    if not matches:
        raise FileNotFoundError(f"source archive has no member ending with {suffix}")
    # Prefer the Xiaomi Beryllium tree when multiple copies exist.
    matches.sort(key=lambda name: (
        "arch/arm64/boot/dts/xiaomi/beryllium/" not in name,
        len(name),
        name,
    ))
    return matches[0]


def read_zip_text(archive: zipfile.ZipFile, suffix: str) -> tuple[str, str]:
    member = zip_member(archive, suffix)
    return archive.read(member).decode("utf-8", errors="replace"), member


def panel_facts(text: str) -> dict:
    facts = {}
    patterns = {
        "width": r"qcom,mdss-dsi-panel-width\s*=\s*<([0-9]+)>",
        "height": r"qcom,mdss-dsi-panel-height\s*=\s*<([0-9]+)>",
        "fps": r"qcom,mdss-dsi-panel-framerate\s*=\s*<([0-9]+)>",
        "hfp": r"qcom,mdss-dsi-h-front-porch\s*=\s*<([0-9]+)>",
        "hbp": r"qcom,mdss-dsi-h-back-porch\s*=\s*<([0-9]+)>",
        "hsw": r"qcom,mdss-dsi-h-pulse-width\s*=\s*<([0-9]+)>",
        "vfp": r"qcom,mdss-dsi-v-front-porch\s*=\s*<([0-9]+)>",
        "vbp": r"qcom,mdss-dsi-v-back-porch\s*=\s*<([0-9]+)>",
        "vsw": r"qcom,mdss-dsi-v-pulse-width\s*=\s*<([0-9]+)>",
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, text)
        facts[key] = int(match.group(1)) if match else None
    facts["init_markers"] = {
        marker: marker.lower() in text.lower()
        for marker in ("FF 22", "11 01", "29 0A", "FF 10")
    }
    facts["select_clocks"] = re.search(
        r'qcom,dsi-select-clocks\s*=\s*([^;]+);', text
    ).group(1).strip() if "qcom,dsi-select-clocks" in text else None
    return facts


def touch_facts(text: str) -> dict:
    return {
        "nvt_compatible": "novatek,NVT-ts_mi845" in text,
        "nvt_reg_0x62": bool(re.search(r"novatek@62\s*\{[\s\S]{0,300}?reg\s*=\s*<0x62>", text)),
        "fts_compatible": "focaltech,focal" in text,
        "fts_reg_0x38": bool(re.search(r"focaltech@38\s*\{[\s\S]{0,180}?reg\s*=\s*<0x38>", text)),
        "irq_gpio31": bool(re.search(r"(?:interrupts\s*=\s*<31|irq-gpio\s*=\s*<&tlmm\s+31)", text)),
        "reset_gpio32": bool(re.search(r"reset-(?:tddi|gpio)\s*=\s*<&tlmm\s+32", text)),
        "fts_release_state": "beryllium_ts_release" in text,
    }


def require_reference(name: str, checks: dict, report: list[str]) -> None:
    failed = [key for key, value in checks.items() if not value]
    report.append(f"{name}: " + ("PASS" if not failed else "GAPS=" + ",".join(failed)))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-root", type=Path, required=True)
    parser.add_argument("--v1-root", type=Path, required=True)
    parser.add_argument("--hydra-source-zip", type=Path, required=True)
    parser.add_argument("--working-boot", type=Path, required=True)
    parser.add_argument("--rom-boot", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    report = [
        "SynThink proven Linux 5.4 reference comparison",
        "References: SynThinkV1-5.4 pinned source and SynThink-5.4.302 archived source/boot pair.",
        "This is a source/boot-container comparison, not a substitute for physical 6.18 boot acceptance.",
        "",
    ]
    result = {
        "references": {
            "synthinkv1_commit": "e55932f48699ce2d5a264a1084482bc0841d58eb",
            "synthink_5_4_source_sha256": sha256(args.hydra_source_zip),
            "working_boot_sha256": sha256(args.working_boot),
            "rom_boot_sha256": sha256(args.rom_boot),
        },
        "lineages": {},
        "target_6_18": {},
        "gaps": [],
        "physical_boot_6_18": "NOT_TESTED_BY_CI",
    }

    v1_panel = read_file(args.v1_root, V1_PANEL)
    v1_board = read_file(args.v1_root, V1_BOARD)
    v1_clocks = read_file(args.v1_root, V1_CLOCKS)
    v1_pinctrl = read_file(args.v1_root, V1_PINCTRL)
    with zipfile.ZipFile(args.hydra_source_zip) as archive:
        h_panel, h_panel_path = read_zip_text(archive, PANEL_NAME)
        h_board, h_board_path = read_zip_text(archive, BOARD_NAME)
        h_clocks, h_clocks_path = read_zip_text(archive, CLOCKS_NAME)
        h_pinctrl, h_pinctrl_path = read_zip_text(archive, PINCTRL_NAME)

    for name, panel, board, clocks, pinctrl in (
        ("SynThinkV1-5.4", v1_panel, v1_board, v1_clocks, v1_pinctrl),
        ("SynThink-5.4.302", h_panel, h_board, h_clocks, h_pinctrl),
    ):
        p = panel_facts(panel)
        t = touch_facts(board)
        c = {
            "four_dsi_clock_resources": all(x in clocks for x in (
                "BYTECLK_MUX_0_CLK", "PCLK_MUX_0_CLK",
                "BYTECLK_SRC_0_CLK", "PCLK_SRC_0_CLK",
                "src_byte_clk0", "src_pixel_clk0",
            )),
            "gpio31_input": bool(re.search(
                r'pins\s*=\s*"gpio31";[\s\S]{0,180}?input-enable;', pinctrl
            )),
            "gpio32_active_and_sleep": "ts_reset_active" in pinctrl and "ts_reset_suspend" in pinctrl,
        }
        checks = {
            "panel_1080x2246_60hz": (p["width"], p["height"], p["fps"]) == (1080, 2246, 60),
            "panel_porches_40_44_20_15_8_2": (
                p["hfp"], p["hbp"], p["hsw"], p["vfp"], p["vbp"], p["vsw"]
            ) == (40, 44, 20, 15, 8, 2),
            "panel_init_markers": all(p["init_markers"].values()),
            "nvt_node_at_0x62": t["nvt_compatible"] and t["nvt_reg_0x62"],
            "fts_node_at_0x38": t["fts_compatible"] and t["fts_reg_0x38"],
            "touch_gpio_irq_reset_contract": t["irq_gpio31"] and t["reset_gpio32"],
            "four_dsi_clock_resources": c["four_dsi_clock_resources"],
            "touch_pinctrl_active_sleep": c["gpio31_input"] and c["gpio32_active_and_sleep"],
        }
        result["lineages"][name] = {
            "panel": p, "touch": t, "clock_and_pinctrl": c,
            "source_paths": {
                "panel": h_panel_path if name == "SynThink-5.4.302" else V1_PANEL,
                "board": h_board_path if name == "SynThink-5.4.302" else V1_BOARD,
                "clocks": h_clocks_path if name == "SynThink-5.4.302" else V1_CLOCKS,
                "pinctrl": h_pinctrl_path if name == "SynThink-5.4.302" else V1_PINCTRL,
            },
            "checks": checks,
        }
        require_reference(name, checks, report)

    target = args.target_root
    target_common = read_file(target, "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi")
    target_board = read_file(target, "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-mp-v2.1-tianma.dts")
    target_panel = read_file(target, "drivers/gpu/drm/panel/panel-novatek-nt36672a.c")
    target_touch = read_file(target, "drivers/input/touchscreen/novatek-nvt-ts.c")
    target_facts = {
        "panel_1080x2246": ".hdisplay\t= 1080" in target_panel and ".vdisplay\t= 2246" in target_panel,
        "panel_mode_clock_161331": ".clock\t\t= 161331" in target_panel,
        "panel_rails_reset_backlight": all(x in target_common for x in (
            "vddio-supply = <&vreg_l14a_1p8>;",
            "vddpos-supply = <&lab>;",
            "vddneg-supply = <&ibb>;",
            "reset-gpios = <&tlmm 6 GPIO_ACTIVE_LOW>;",
            "backlight = <&pmi8998_wled>;",
        )),
        "nvt_driver_matches_6_18_binding": (
            '.compatible = "novatek,nt36672a-ts"' in target_touch
            and "nvt_nt36672a_ts_data" in target_touch
        ),
        "target_dts_uses_vendor_5_4_nvt_address_0x62": bool(
            re.search(r"touchscreen@62\s*\{[\s\S]{0,220}?reg\s*=\s*<0x62>", target_board)
        ),
        "target_declares_fts_node": "focaltech@38" in target_board,
        "target_declares_dsi_clock_sources": all(x in target_common for x in (
            "BYTECLK_SRC_0_CLK", "PCLK_SRC_0_CLK", "src_byte_clk0", "src_pixel_clk0"
        )),
    }
    result["target_6_18"] = target_facts
    for key, value in target_facts.items():
        report.append("6.18 " + key + ": " + ("PASS" if value else "GAP"))
        if not value:
            result["gaps"].append(key)

    report.extend([
        "",
        "Interpretation:",
        "- Both 5.4 source lineages are evaluated independently; 5.10 is not used as the only reference.",
        "- A 6.18 GAP means the source contract differs and needs an explicit driver/binding justification or a port fix.",
        "- The NVT I2C address mismatch is treated as a high-priority review item, not silently normalized.",
        "- The archived SynThink-5.4 working boot image and ROM boot image are SHA-256 recorded; CI does not flash either image.",
        "- Physical 6.18 acceptance still requires device evidence: POCO splash -> Android bootanimation completes -> HOME foreground.",
    ])
    result["audit_result"] = "REFERENCE_GAPS_FOUND" if result["gaps"] else "SOURCE_REFERENCE_MATCH"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(report) + "\n\n" + json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("\n".join(report))
    print("Audit JSON:", json.dumps(result, sort_keys=True))
    # Report-only by design: do not block the independent kernel build pipeline.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
