#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Compare Beryllium boot-critical port invariants with two known-good 5.4 baselines."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def require(path: Path, label: str, markers: list[str], errors: list[str]) -> None:
    if not path.is_file():
        errors.append(f"{label}: file missing: {path}")
        return
    text = path.read_text(encoding="utf-8", errors="replace")
    missing = [marker for marker in markers if marker not in text]
    if missing:
        errors.append(f"{label}: missing markers: {missing}")


def locate(root: Path, suffix: str) -> Path | None:
    matches = list(root.rglob(suffix))
    return matches[0] if len(matches) == 1 else None


def audit(args: argparse.Namespace) -> dict:
    errors: list[str] = []
    reports: dict[str, dict] = {}

    v1_board = args.v1_board
    v1_panel = args.v1_panel
    v1_board_markers = [
        'qcom,dsi-default-panel = <&dsi_tianma_fhd_nt36672a_video>;',
        'vddio-supply = <&pm8998_l14>;',
        'lab-supply = <&lab_regulator>;',
        'ibb-supply = <&ibb_regulator>;',
        'novatek,reset-gpio = <&tlmm 32 0x00>;',
        'novatek,irq-gpio = <&tlmm 31 0x2001>;',
        'pinctrl-names = "pmx_ts_active", "pmx_ts_suspend";',
    ]
    v1_panel_markers = [
        'qcom,mdss-dsi-panel-width = <1080>;',
        'qcom,mdss-dsi-panel-height = <2246>;',
        'qcom,mdss-dsi-h-front-porch = <40>;',
        'qcom,mdss-dsi-h-back-porch = <44>;',
        'qcom,mdss-dsi-h-pulse-width = <20>;',
        'qcom,mdss-dsi-v-front-porch = <15>;',
        'qcom,mdss-dsi-v-back-porch = <8>;',
        'qcom,mdss-dsi-v-pulse-width = <2>;',
        '15 01 00 00 00 00 02 FF 22',
        '15 00 00 00 00 00 02 11 01',
        '15 00 00 00 00 00 02 29 0A',
    ]
    require(v1_board, "SynThinkV1-5.4 board DTS", v1_board_markers, errors)
    require(v1_panel, "SynThinkV1-5.4 Tianma panel DTS", v1_panel_markers, errors)

    s54_board = locate(args.s54_root, "beryllium-p0.dtsi")
    s54_panel = locate(args.s54_root, "dsi-panel-tianma-fhd-nt36672a-video.dtsi")
    if s54_board is None:
        errors.append("SynThink-5.4 release source: expected exactly one beryllium-p0.dtsi")
    else:
        require(s54_board, "SynThink-5.4 board DTS", v1_board_markers, errors)
    if s54_panel is None:
        errors.append("SynThink-5.4 release source: expected exactly one Tianma NT36672A panel DTS")
    else:
        require(s54_panel, "SynThink-5.4 Tianma panel DTS", v1_panel_markers, errors)

    target_panel = args.target_panel.read_text(encoding="utf-8")
    target_common = args.target_common.read_text(encoding="utf-8")
    target_board = args.target_board.read_text(encoding="utf-8")
    target_touch = args.target_touch.read_text(encoding="utf-8")

    target_panel_markers = [
        ".clock\t\t= 161331,",
        ".hdisplay\t= 1080,",
        ".hsync_start\t= 1080 + 40,",
        ".hsync_end\t= 1080 + 40 + 20,",
        ".htotal\t\t= 1080 + 40 + 20 + 44,",
        ".vdisplay\t= 2246,",
        ".vsync_start\t= 2246 + 15,",
        ".vsync_end\t= 2246 + 15 + 2,",
        ".vtotal\t\t= 2246 + 15 + 2 + 8,",
        "{ .data = {0xFF, 0x22} }",
        "{ .data = {0x11, 0x01} }",
        "{ .data = {0x29, 0x0A} }",
        "{ .data = {0xFF, 0x10} }",
    ]
    target_common_markers = [
        'vddio-supply = <&vreg_l14a_1p8>;',
        'vddpos-supply = <&lab>;',
        'vddneg-supply = <&ibb>;',
        'backlight = <&pmi8998_wled>;',
        'reset-gpios = <&tlmm 6 GPIO_ACTIVE_LOW>;',
        'pins = "gpio31";',
        'pins = "gpio32";',
    ]
    target_board_markers = [
        'reset-gpios = <&tlmm 32 GPIO_ACTIVE_LOW>;',
        'iovcc-supply = <&vreg_l14a_1p8>;',
        'vcc-supply = <&lab>;',
        'touchscreen-size-x = <1080>;',
        'touchscreen-size-y = <2246>;',
    ]
    target_touch_markers = [
        '"novatek,nt36672a-ts"',
        'devm_regulator_bulk_get',
        'devm_gpiod_get',
    ]
    for label, source, markers in (
        ("Linux 6.18 panel driver", target_panel, target_panel_markers),
        ("Linux 6.18 common DTS", target_common, target_common_markers),
        ("Linux 6.18 MP v2.1 DTS", target_board, target_board_markers),
        ("Linux 6.18 NVT driver", target_touch, target_touch_markers),
    ):
        missing = [marker for marker in markers if marker not in source]
        reports[label] = {"result": "PASS" if not missing else "FAIL", "missing": missing}
        if missing:
            errors.append(f"{label}: missing {missing}")

    reports["SynThinkV1-5.4 baseline"] = {
        "result": "PASS" if not any("SynThinkV1-5.4" in e for e in errors) else "FAIL",
        "commit": args.v1_commit,
    }
    reports["SynThink-5.4 baseline"] = {
        "result": "PASS" if not any("SynThink-5.4" in e for e in errors) else "FAIL",
        "release": args.s54_release,
        "source_archive_sha256": args.s54_sha256,
        "board_dts": str(s54_board) if s54_board else None,
        "panel_dts": str(s54_panel) if s54_panel else None,
    }
    return {
        "result": "PASS" if not errors else "FAIL",
        "target": "Linux 6.18 / POCO F1 Beryllium / Tianma NT36672A + Novatek NVT",
        "baselines": reports,
        "errors": errors,
        "limitations": [
            "Source-level parity does not prove the physical device boots.",
            "This audit does not validate the Arrow boot image, DTBO selection, AVB trust chain, or bootanimation/HOME.",
            "Legacy Qualcomm downstream panel properties are mapped to the Linux 6.18 DRM panel driver and standard regulator/GPIO bindings; source text is not copied verbatim.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--s54-root", type=Path, required=True)
    parser.add_argument("--v1-board", type=Path, required=True)
    parser.add_argument("--v1-panel", type=Path, required=True)
    parser.add_argument("--v1-commit", required=True)
    parser.add_argument("--s54-release", required=True)
    parser.add_argument("--s54-sha256", required=True)
    parser.add_argument("--target-panel", type=Path, required=True)
    parser.add_argument("--target-common", type=Path, required=True)
    parser.add_argument("--target-board", type=Path, required=True)
    parser.add_argument("--target-touch", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = audit(args)
    rendered = json.dumps(report, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
