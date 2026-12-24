#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Compare Beryllium bring-up invariants across both boot-confirmed SynThink 5.4 trees and Linux 6.18.

This is a source-port audit, not a claim that source equality proves boot.
It records exact source files/hashes and extracts hardware-critical tokens so
Linux 6.18 API differences can be reviewed without blindly copying 5.4 code.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

BOARD_FILES = (
    "beryllium-p0-v2.dts",
    "beryllium-p0-v2.1.dts",
    "beryllium-p1-v2.1.dts",
    "beryllium-p2-v2.1.dts",
    "beryllium-mp-v2.1.dts",
)
CRITICAL_PATTERNS = {
    "board_identity": r"qcom,(?:board-id|msm-id)\s*=\s*<[^>]+>",
    "panel_selection": r"(?:qcom,dsi-default-panel|display_panel|dsi_tianma_fhd_nt36672a_video)[^;]*",
    "panel_compatible": r"(?:tianma,fhd-video|novatek,nt36672a|novatek,nt36672a-ts|novatek,NVT-ts_mi845|novatek,NVT-ts)",
    "touch_i2c_contract": r"(?:novatek@62|reg\s*=\s*<0x62>|I2C_HW_Address 0x62|I2C_FW_Address 0x01)",
    "panel_dimensions": r"(?:panel-width|width|touchscreen-size-x)[^;]*|(?:panel-height|height|touchscreen-size-y)[^;]*",
    "panel_timing": r"(?:h-front-porch|h-back-porch|h-pulse-width|v-front-porch|v-back-porch|v-pulse-width|pixel-clock|clock)[^;]*",
    "panel_supply": r"(?:vddio|vddpos|vddneg|lab|ibb|vci)[^;]*",
    "touch_irq_reset": r"(?:interrupts|irq-gpios|reset-gpios|platform-reset-gpio)[^;]*",
    "touch_pinctrl": r"(?:pinctrl-[0-9]+|pinctrl-names)[^;]*",
    "dsi_clock": r"(?:qcom,dsi-select-clocks|BYTECLK_SRC_0_CLK|PCLK_SRC_0_CLK|src_byte_clk0|src_pixel_clk0)[^;]*",
    "nvt_pm": r"(?:enable_irq_wake|disable_irq_wake|gesture|suspend|resume)[^;]*",
    "fts_pm": r"(?:enable_irq_wake|disable_irq_wake|FTS_GESTURE_EN|lpwg_mode|suspend|resume)[^;]*",
}
PANEL_FILES = (
    "dsi-panel-tianma-fhd-nt36672a-video.dtsi",
    "dsi-panel-ebbg-fhd-ft8719-video.dtsi",
)
COMMON_FILES = (
    "beryllium-p0.dtsi",
    "beryllium-mp.dtsi",
    "beryllium-p0-pinctrl.dtsi",
    "xiaomi-common-sde-display.dtsi",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def find_file(root: Path, filename: str) -> Path | None:
    matches = sorted(root.rglob(filename))
    return matches[0] if matches else None


def summarize_file(root: Path, filename: str) -> dict:
    path = find_file(root, filename)
    if path is None:
        return {"present": False, "filename": filename}
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    extracted = {}
    for name, pattern in CRITICAL_PATTERNS.items():
        hits = re.findall(pattern, text, flags=re.IGNORECASE | re.MULTILINE)
        if hits:
            extracted[name] = sorted({re.sub(r"\s+", " ", hit.strip()) for hit in hits})[:80]
    return {
        "present": True,
        "path": str(path.relative_to(root)),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": len(raw),
        "extracted": extracted,
    }


def summarize_tree(root: Path, label: str) -> dict:
    files = {}
    expected = list(BOARD_FILES) + list(PANEL_FILES) + list(COMMON_FILES)
    for filename in expected:
        files[filename] = summarize_file(root, filename)
    # Also inventory matching driver source files; names differ between
    # downstream 5.4 and mainline 6.18, so record paths and hashes by token.
    driver_inventory = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in {".c", ".h"}:
            continue
        low = path.name.lower()
        if any(token in low for token in ("nt36", "novatek", "focaltech", "dsi_panel", "nt36672")):
            driver_inventory.append({
                "path": str(path.relative_to(root)),
                "sha256": sha256(path),
                "bytes": path.stat().st_size,
            })
    return {
        "label": label,
        "root": str(root),
        "board_file_count": sum(files[name]["present"] for name in BOARD_FILES),
        "files": files,
        "touch_display_driver_inventory": driver_inventory[:300],
    }




def parse_downstream_dsi_commands(path: Path | None) -> list[list[int]]:
    if path is None:
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"qcom,mdss-dsi-on-command\s*=\s*\[(.*?)\]\s*;", text, re.S)
    if not match:
        return []
    payload = re.sub(r"/\*.*?\*/", "", match.group(1), flags=re.S)
    values = [int(token, 16) for token in re.findall(r"(?<![A-Za-z0-9_])([0-9a-fA-F]{2})(?![A-Za-z0-9_])", payload)]
    packets = []
    offset = 0
    while offset < len(values):
        if offset + 7 > len(values):
            return []
        length = values[offset + 6]
        end = offset + 7 + length
        if end > len(values):
            return []
        packets.append(values[offset + 7:end])
        offset = end
    return packets


def parse_mainline_dsi_commands(path: Path | None) -> list[list[int]]:
    if path is None:
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    packets = []
    for name in ("tianma_fhd_video_on_cmds_1", "tianma_fhd_video_on_cmds_2"):
        match = re.search(rf"{name}\[\]\s*=\s*\{{(.*?)\n\}};", text, re.S)
        if not match:
            return []
        for data in re.findall(r"\.data\s*=\s*\{([^}]+)\}", match.group(1)):
            values = [int(token, 16) for token in re.findall(r"0x([0-9a-fA-F]{1,2})", data)]
            if values:
                packets.append(values)
    return packets


def panel_command_audit(root: Path) -> dict:
    dtsi = find_file(root, "dsi-panel-tianma-fhd-nt36672a-video.dtsi")
    driver = find_file(root, "panel-novatek-nt36672a.c")
    downstream = parse_downstream_dsi_commands(dtsi)
    mainline = parse_mainline_dsi_commands(driver)
    return {
        "downstream_dtsi": {
            "path": str(dtsi.relative_to(root)) if dtsi else None,
            "packet_count": len(downstream),
            "payload_bytes": sum(map(len, downstream)),
            "packets": [[f"0x{byte:02x}" for byte in packet] for packet in downstream],
        },
        "mainline_panel_driver": {
            "path": str(driver.relative_to(root)) if driver else None,
            "packet_count": len(mainline),
            "payload_bytes": sum(map(len, mainline)),
            "packets": [[f"0x{byte:02x}" for byte in packet] for packet in mainline],
        },
        "within_tree_payload_match": bool(downstream) and bool(mainline) and downstream == mainline,
        "note": "Downstream DTS packets and mainline C arrays are reported separately; compare them cross-tree below.",
    }



def extract_braced_node(source: str, node: str) -> str:
    match = re.search(r"(?m)^\s*" + re.escape(node) + r"\s*\{", source)
    if not match:
        return ""
    opening = source.find("{", match.start())
    depth = 0
    for index in range(opening, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[opening + 1:index]
    return ""


def summarize_nvt_reference(root: Path) -> dict:
    p0 = find_file(root, "beryllium-p0.dtsi")
    if p0 is None:
        return {"p0_dtsi": None, "nodes": [], "driver_compatibles": []}
    source = p0.read_text(encoding="utf-8", errors="replace")
    names = re.findall(r"(?m)^\s*([A-Za-z0-9,_-]+@[0-9a-fA-F]+)\s*\{", source)
    nodes = []
    for name in names:
        if "nvt" not in name.lower() and "novatek" not in name.lower() and "touchscreen" not in name.lower():
            continue
        body = extract_braced_node(source, name)
        nodes.append({
            "node": name,
            "compatible": re.findall(r'compatible\s*=\s*"([^"]+)"', body),
            "reg": re.findall(r"reg\s*=\s*<([^>]+)>", body),
            "gpio_properties": re.findall(r"(?:irq|reset|platform-reset)[^;]*;", body),
            "supply_properties": re.findall(r"(?:vddio|lab|ibb|vcc|iovcc)[^;]*;", body),
            "pinctrl_properties": re.findall(r"pinctrl-[0-9]+\s*=\s*<[^;]+;", body),
        })
    drivers = []
    for path in sorted(root.rglob("nt36xxx.c")):
        text = path.read_text(encoding="utf-8", errors="replace")
        compatibles = re.findall(r'\.compatible\s*=\s*"([^"]+)"', text)
        if compatibles:
            drivers.append({
                "path": str(path.relative_to(root)),
                "compatible": sorted(set(compatibles)),
            })
    return {
        "p0_dtsi": str(p0.relative_to(root)),
        "nodes": nodes,
        "driver_compatibles": drivers,
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--synthinkv1-root", type=Path, required=True)
    parser.add_argument("--synthink54-root", type=Path, required=True)
    parser.add_argument("--target-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    trees = [
        summarize_tree(args.synthinkv1_root.resolve(), "SynThinkV1-5.4 @ e285e4b589401c5d6ca399184e12fa0a0d83b6d0"),
        summarize_tree(args.synthink54_root.resolve(), "SynThink-5.4 source-5.4.302 @ asset SHA256 38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9"),
        summarize_tree(args.target_root.resolve(), "SynThink-6.18 current checkout"),
    ]
    target_root = args.target_root.resolve()
    target_files = {
        name: summarize_file(target_root, name)
        for name in (
            "sdm845-xiaomi-beryllium-common.dtsi",
            "sdm845-xiaomi-beryllium-p0-v2-tianma.dts",
            "sdm845-xiaomi-beryllium-p0-v2.1-tianma.dts",
            "sdm845-xiaomi-beryllium-p1-v2.1-tianma.dts",
            "sdm845-xiaomi-beryllium-p2-v2.1-tianma.dts",
            "sdm845-xiaomi-beryllium-mp-v2.1-tianma.dts",
            "panel-novatek-nt36672a.c",
            "novatek-nvt-ts.c",
        )
    }
    target_present = sum(item["present"] for item in target_files.values())
    panel_v1 = panel_command_audit(args.synthinkv1_root.resolve())
    panel_s54 = panel_command_audit(args.synthink54_root.resolve())
    panel_618 = panel_command_audit(args.target_root.resolve())
    def compare_packets(reference: dict, target: dict, reference_key: str, target_key: str) -> dict:
        left = reference[reference_key]["packets"]
        right = target[target_key]["packets"]
        # The downstream GCDB table carries standard sleep-out/display-on
        # DCS commands; Linux 6.18 sends those separately with explicit delays.
        if reference_key == "downstream_dtsi" and target_key == "mainline_panel_driver":
            left = [packet for packet in left if packet not in (["0x11", "0x00"], ["0x29", "0x00"])]
        return {
            "reference_packet_count": len(left),
            "target_packet_count": len(right),
            "exact_payload_match": bool(left) and bool(right) and left == right,
            "review_required": not left or not right or left != right,
        }
    report = {
        "result": "PASS" if all(tree["board_file_count"] == len(BOARD_FILES) for tree in trees[:2]) and target_present == len(target_files) else "BLOCKED_REFERENCE_FILES_MISSING",
        "target_linux_6_18_files": target_files,
        "purpose": "Cross-reference boot-confirmed 5.4 device ports; do not blindly copy downstream APIs into Linux 6.18.",
        "device": "Xiaomi POCO F1 Beryllium / SDM845",
        "trees": trees,
        "nvt_reference_details": {
            "SynThinkV1-5.4": summarize_nvt_reference(args.synthinkv1_root.resolve()),
            "SynThink-5.4": summarize_nvt_reference(args.synthink54_root.resolve()),
        },
        "panel_command_comparison": {
            "SynThinkV1-5.4": panel_v1,
            "SynThink-5.4": panel_s54,
            "SynThink-6.18": panel_618,
            "SynThinkV1_to_SynThink54": compare_packets(panel_v1, panel_s54, "downstream_dtsi", "downstream_dtsi"),
            "SynThinkV1_to_Linux618": compare_packets(panel_v1, panel_618, "downstream_dtsi", "mainline_panel_driver"),
            "SynThink54_to_Linux618": compare_packets(panel_s54, panel_618, "downstream_dtsi", "mainline_panel_driver"),
        },
        "review_rules": [
            "Treat 5.4 board DTS, panel power/timing, GPIO/pinctrl, touch and suspend/resume paths as known-working references only where supported by device evidence.",
            "Port hardware values and sequencing; adapt drivers and bindings to Linux 6.18 APIs.",
            "Do not enable NVT and FTS simultaneously because their Beryllium variants share physical IRQ/reset resources.",
            "Keep board revision differences separate; never select a DTB by filename or assume all five revisions are identical.",
            "Source/compile comparison is not proof of bootanimation or HOME; physical acceptance still requires runtime evidence.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "result": report["result"],
        "board_file_count": {tree["label"]: tree["board_file_count"] for tree in trees},
        "report": str(args.output),
    }, indent=2))
    return 0 if report["result"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
