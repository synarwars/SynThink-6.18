#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Compare Beryllium boot-critical source against two user-confirmed SynThink 5.4 references.

This is a source/provenance audit, not a claim that the current 6.18 candidate boots.
It intentionally reports semantic differences instead of copying downstream code.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
from pathlib import Path

REFERENCE_FILES = {
    "board_dts": [
        "arch/arm64/boot/dts/xiaomi/beryllium/beryllium-p0.dtsi",
        "arch/arm64/boot/dts/xiaomi/beryllium/beryllium-mp.dtsi",
    ],
    "pinctrl_dts": [
        "arch/arm64/boot/dts/xiaomi/beryllium/beryllium-p0-pinctrl.dtsi",
        "arch/arm64/boot/dts/xiaomi/beryllium/beryllium-mp-pinctrl.dtsi",
    ],
    "tianma_panel_dts": [
        "arch/arm64/boot/dts/xiaomi/beryllium/display/dsi-panel-tianma-fhd-nt36672a-video.dtsi",
    ],
    "display_overlay": [
        "arch/arm64/boot/dts/xiaomi/common/xiaomi-common-sde-display.dtsi",
    ],
    "nvt_driver": [
        "drivers/input/touchscreen/nt36xxx_los/nt36xxx.c",
        "drivers/input/touchscreen/nt36xxx/nt36xxx.c",
    ],
    "fts_driver": [
        "drivers/input/touchscreen/focaltech_touch_mi/focaltech_core.c",
    ],
    "defconfig": [
        "arch/arm64/configs/vendor/hydra_defconfig",
        "arch/arm64/configs/vendor/synthink_defconfig",
    ],
}

CURRENT_FILES = {
    "common_dts": "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi",
    "mp_v21_dts": "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-mp-v2.1-tianma.dts",
    "p0_v2_dts": "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-p0-v2-tianma.dts",
    "panel_driver": "drivers/gpu/drm/panel/panel-novatek-nt36672a.c",
    "nvt_driver": "drivers/input/touchscreen/novatek-nvt-ts.c",
    "config_fragment": "arch/arm64/configs/synthink_beryllium.config",
    "gcc_driver": "drivers/clk/qcom/gcc-sdm845.c",
    "smmu_driver": "drivers/iommu/arm/arm-smmu/arm-smmu.c",
}

MARKERS = {
    "panel": r"tianma|nt36672a|panel-supply|vddio|vddpos|vddneg|lab|ibb|wled|reset|porch|clock|framerate|display-timings|dsi.*clk|BYTECLK|PCLK",
    "touch": r"novatek|nt36672|NVT|touchscreen|irq|interrupt|gpio31|gpio32|reset|pinctrl|vddio|iovcc|lab-supply|ibb-supply|firmware|fw-name|gesture|enable_irq_wake|disable_irq_wake|chip_id|wake_type",
    "board": r"board-id|msm-id|sdm845-v2|compatible|no-asid-retention|gcc-sdm845|pinctrl",
    "config": r"CONFIG_(ARCH_SDM845|MACH_XIAOMI|DRM|DRM_PANEL|TOUCHSCREEN|NOVATEK|FTS|QCOM_KGSL|POWER_RESET|SCHED|CPU_FREQ|KSU|KSU_MANUAL_HOOK)",
}

def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def locate(root: Path, candidates: list[str]) -> Path | None:
    for candidate in candidates:
        path = root / candidate
        if path.is_file():
            return path
    return None

def excerpts(path: Path, pattern: str, limit: int = 180) -> list[str]:
    rx = re.compile(pattern, re.I)
    out = []
    for number, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
        if rx.search(line):
            out.append(f"{number}: {line.strip()}")
            if len(out) >= limit:
                out.append("[truncated]")
                break
    return out

def report_tree(label: str, root: Path, *, reference: bool) -> dict:
    result = {"root": str(root), "files": {}, "semantic_excerpts": {}}
    candidates = REFERENCE_FILES if reference else {
        key: [value] for key, value in CURRENT_FILES.items()
    }
    for category, paths in candidates.items():
        path = locate(root, paths)
        if path is None:
            result["files"][category] = {"status": "MISSING", "candidates": paths}
            continue
        result["files"][category] = {
            "status": "FOUND", "path": str(path.relative_to(root)),
            "size": path.stat().st_size, "sha256": sha(path),
        }
        if "nvt" in category or "fts" in category:
            families = ["touch"]
        elif "defconfig" in category or "config" in category:
            families = ["config"]
        elif "dts" in category or "pinctrl" in category or "board" in category:
            families = ["board", "panel", "touch"]
        else:
            families = ["panel"]
        pattern = "|".join(f"(?:{MARKERS[family]})" for family in families)
        result["semantic_excerpts"][category] = excerpts(path, pattern)
        if category == "board_dts":
            status = root / "SYNTHINK_STATUS.md"
            if status.is_file():
                result["files"]["owner_boot_status"] = {
                    "status": "FOUND", "path": "SYNTHINK_STATUS.md",
                    "size": status.stat().st_size, "sha256": sha(status),
                }
                result["semantic_excerpts"]["owner_boot_status"] = excerpts(
                    status, r"known.boot|black screen|not device.verified|booted|boot baseline|baseline", 100
                )
    return result

def make_unified_diff(left: Path, right: Path, left_name: str, right_name: str) -> list[str]:
    a = left.read_text(errors="replace").splitlines()
    b = right.read_text(errors="replace").splitlines()
    return list(difflib.unified_diff(a, b, fromfile=left_name, tofile=right_name, n=2))[:500]

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--current", type=Path, required=True)
    ap.add_argument("--synthinkv1", type=Path, required=True)
    ap.add_argument("--synthink54", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--metadata", type=Path, required=True)
    args = ap.parse_args()

    report = {
        "title": "SynThink Beryllium proven-5.4 reference comparison for Linux 6.18",
        "scope": "Source provenance and boot-critical semantic comparison only; no physical boot claim.",
        "metadata": json.loads(args.metadata.read_text(encoding="utf-8")),
        "trees": {
            "SynThink-6.18-current": report_tree("current", args.current, reference=False),
            "SynThinkV1-5.4": report_tree("synthinkv1", args.synthinkv1, reference=True),
            "SynThink-5.4": report_tree("synthink54", args.synthink54, reference=True),
        },
        "interpretation": [
            "The two 5.4 trees are independent references; neither is replaced by the 5.10 comparison.",
            "A matching compatible or DTS property does not prove that Linux 6.18 has an equivalent driver lifecycle.",
            "Downstream FTS/NVT firmware, IRQ-wake, DSI and panel power code must not be copied without protocol/API and runtime review.",
            "Differences are classified for review; this report never approves flashing.",
        ],
    }

    current = args.current
    for ref_name, ref_root in (("SynThinkV1-5.4", args.synthinkv1), ("SynThink-5.4", args.synthink54)):
        diffs = {}
        for category, candidates in REFERENCE_FILES.items():
            ref_file = locate(ref_root, candidates)
            if ref_file is None:
                continue
            # Compare only same-generation DTS files with the nearest 6.18 board/panel source.
            target = None
            if category == "board_dts":
                target = current / CURRENT_FILES["common_dts"]
            elif category == "tianma_panel_dts":
                target = current / CURRENT_FILES["panel_driver"]
            elif category == "nvt_driver":
                target = current / CURRENT_FILES["nvt_driver"]
            if target and target.is_file():
                diffs[category] = make_unified_diff(ref_file, target, f"{ref_name}/{ref_file.name}", f"6.18/{target.name}")
        report.setdefault("cross_generation_diffs", {})[ref_name] = diffs

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    lines = [
        report["title"],
        "Physical boot status: NOT TESTED BY THIS CI.",
        "References: SynThinkV1-5.4 and SynThink-5.4 are audited separately.",
    ]
    for tree_name, tree in report["trees"].items():
        lines.append(f"\n[{tree_name}]")
        for category, item in tree["files"].items():
            lines.append(f"{category}: {item['status']} {item.get('path', '')} {item.get('sha256', '')}")
    lines += [
        "\nReview findings:",
        "- Inspect the JSON report for source hashes, panel/touch/board/config excerpts and bounded unified diffs.",
        "- Any missing source path or unresolved hardware semantic is a pending item, not a pass.",
        "- No downstream source is automatically transplanted into 6.18.",
    ]
    print("\n".join(lines))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
