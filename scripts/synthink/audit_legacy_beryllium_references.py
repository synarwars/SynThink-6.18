#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Cross-check Beryllium hardware port against pinned SynThink 5.4 references."""
from __future__ import annotations
import argparse, json, re
from pathlib import Path

VARIANTS = {
    "p0-v2": (60, 0x20000, "sdm845-v2.dtsi", "beryllium-p0-v2.dts"),
    "p0-v2.1": (60, 0x20001, "sdm845-v2.1.dtsi", "beryllium-p0-v2.1.dts"),
    "p1-v2.1": (61, 0x20001, "sdm845-v2.1.dtsi", "beryllium-p1-v2.1.dts"),
    "p2-v2.1": (62, 0x20001, "sdm845-v2.1.dtsi", "beryllium-p2-v2.1.dts"),
    "mp-v2.1": (69, 0x20001, "sdm845-v2.1.dtsi", "beryllium-mp-v2.1.dts"),
}

def read(path):
    if not path.is_file():
        raise FileNotFoundError(path)
    return path.read_text(encoding="utf-8", errors="replace")

def node_body(source: str, node: str) -> str:
    match = re.search(r"(?m)^\s*" + re.escape(node) + r"\s*[{]", source)
    if not match:
        return ""
    start = match.end()
    depth = 1
    for index in range(start, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[start:index]
    return ""

def check(rows, name, ok, detail):
    rows.append({"check": name, "status": "PASS" if ok else "BLOCKED", "detail": detail})

def audit(current, v1, hydra, hydra_workflow, v1_workflow):
    rows = []
    for key, (board, revision, soc, v1_name) in VARIANTS.items():
        old = read(v1 / "arch/arm64/boot/dts/xiaomi/beryllium" / v1_name)
        new = read(current / f"arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-{key}-tianma.dts")
        old_ok = soc in old and bool(re.search(r"qcom,board-id\s*=\s*<\s*" + str(board) + r"\s+0\s*>", old))
        new_ok = bool(re.search(r"qcom,board-id\s*=\s*<\s*" + str(board) + r"\s+0\s*>", new)) and bool(re.search(r"qcom,msm-id\s*=\s*<\s*321\s+" + hex(revision) + r"\s*>", new, re.I))
        check(rows, f"{key}: SynThinkV1 board identity", old_ok, f"board {board}; include {soc}")
        check(rows, f"{key}: Linux 6.18 board identity", new_ok, f"board {board}; MSM revision {hex(revision)}")

    v1_dts = read(v1 / "arch/arm64/boot/dts/xiaomi/beryllium/beryllium-p0.dtsi")
    hydra_dts = read(hydra / "arch/arm64/boot/dts/xiaomi/beryllium/beryllium-p0.dtsi")
    current_dts = read(current / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-mp-v2.1-tianma.dts")
    v1_node, hydra_node = node_body(v1_dts, "novatek@62"), node_body(hydra_dts, "novatek@62")
    current_node = node_body(current_dts, "novatek@62")
    v1_header = read(v1 / "drivers/input/touchscreen/nt36xxx_los/nt36xxx.h")
    v1_driver = read(v1 / "drivers/input/touchscreen/nt36xxx_los/nt36xxx.c")
    check(rows, "SynThinkV1 NVT hardware address", "reg = <0x62>" in v1_node and "I2C_HW_Address 0x62" in v1_header,
          "NT36672A hardware address 0x62; firmware/bootloader address 0x01 is separate")
    check(rows, "SynThink-5.4 NVT hardware address", "reg = <0x62>" in hydra_node and "novatek,NVT-ts" in hydra_node and "novatek,NVT-ts" in hydra_driver,
          "SynThink-5.4 reference uses novatek@62 and the matching novatek,NVT-ts driver")
    check(rows, "SynThinkV1 NVT protocol binding", "novatek,NVT-ts_mi845" in v1_driver and "I2C_FW_Address 0x01" in v1_header,
          "vendor NT36xxx driver uses distinct hardware and firmware I2C addresses")
    config = read(current / "arch/arm64/configs/synthink_beryllium.config")
    current_nvt_driver = read(current / "drivers/input/touchscreen/nt36xxx_beryllium/nt36xxx.c")
    current_nvt_header = read(current / "drivers/input/touchscreen/nt36xxx_beryllium/nt36xxx.h")
    check(rows, "Linux 6.18 NVT hardware binding",
          "reg = <0x62>" in current_node and "novatek,NVT-ts_mi845" in current_node and
          "CONFIG_TOUCHSCREEN_NT36XXX_BERYLLIUM=y" in config and
          "I2C_HW_Address 0x62" in current_nvt_header and "I2C_FW_Address 0x01" in current_nvt_header,
          "Beryllium NT36xxx driver binds hardware I2C 0x62 and separate firmware/bootloader I2C 0x01")
    check(rows, "Linux 6.18 NVT electrical setup",
          all(x in current_node for x in ("vddio-supply", "lab-supply", "ibb-supply",
              "novatek,irq-gpio", "novatek,reset-gpio", "pinctrl-names", "pinctrl-0", "pinctrl-1")),
          "preserve proven VDDIO/LAB/IBB, GPIO31 IRQ, GPIO32 reset and active/sleep pinctrl wiring")
    # This is the actual NT36xxx firmware-page/event-buffer protocol, not the generic NT11205 register path.
    check(rows, "Linux 6.18 NT36672A event-buffer protocol",
          all(x in current_nvt_driver for x in ("CTP_I2C_READ", "CTP_I2C_WRITE", "nvt_set_page", "EVENT_BUF_ADDR")) and
          "BOOT_UPDATE_FIRMWARE 0" in current_nvt_header,
          "ported NT36xxx page selection/event-buffer protocol; unverified firmware flashing remains disabled")

    panel_rel = "arch/arm64/boot/dts/xiaomi/beryllium/display/dsi-panel-tianma-fhd-nt36672a-video.dtsi"
    v1_panel, hydra_panel = read(v1 / panel_rel), read(hydra / panel_rel)
    current_panel = read(current / "drivers/gpu/drm/panel/panel-novatek-nt36672a.c")
    for label, source in (("SynThinkV1", v1_panel), ("SynThink-5.4", hydra_panel)):
        found = all(x in source for x in ("<1080>", "<2246>", "<40>", "<44>", "<20>", "<15>", "<8>", "<2>"))
        check(rows, f"{label} Tianma panel geometry", found, "1080x2246@60; HFP/HBP/HSW 40/44/20; VFP/VBP/VSW 15/8/2")
    anchors = ("0xFF, 0x22", "0x11, 0x01", "0x29, 0x0A", "0xFF, 0x10", "0x51, 0xFF", "0x53, 0x24")
    check(rows, "Linux 6.18 Tianma init command anchors", all(x in current_panel for x in anchors),
          "preserve vendor page selection, resolution/UI mode and brightness/control commands")
    check(rows, "Linux 6.18 DRM mode exists",
          all(x in current_panel for x in (".clock", ".hdisplay", ".hsync_start", ".hsync_end", ".htotal", ".vdisplay", ".vsync_start", ".vsync_end", ".vtotal")),
          "DRM mode must be compared with stock live panel mode before changing pixel clock")

    v1_pack = read(v1 / "packaging/beryllium-anykernel.sh")
    hydra_build = read(hydra_workflow)
    current_build = read(current / ".github/workflows/beryllium-recovery-zips.yml")
    check(rows, "SynThinkV1 recovery packaging reference", "anykernel" in v1_pack.lower(),
          "reference creates a recovery installer")
    check(rows, "SynThink-5.4 recovery packaging reference", "AnyKernel3" in hydra_build and "flashable ZIP" in hydra_build,
          "reference workflow creates TWRP/OrangeFox flashable AnyKernel3 ZIP")
    check(rows, "Linux 6.18 package is not mislabeled flashable", "NONFLASHABLE" in current_build,
          "current ZIP is intentionally non-flashable pending stock boot/DTBO/AVB compatibility")

    blocked = [x for x in rows if x["status"] == "BLOCKED"]
    return {"result": "PASS" if not blocked else "BLOCKED",
            "reference_pins": {"SynThinkV1-5.4": "e285e4b589401c5d6ca399184e12fa0a0d83b6d0",
                               "SynThink-5.4": "a6cdae720afc06b73eb724049a653ca2c9c764ca"},
            "summary": {"passed": len(rows)-len(blocked), "blocked": len(blocked), "total": len(rows)},
            "checks": rows, "physical_boot_proven": False, "flash_approval": False}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--current-root", type=Path, required=True)
    p.add_argument("--v1-root", type=Path, required=True)
    p.add_argument("--hydra-root", type=Path, required=True)
    p.add_argument("--hydra-workflow", type=Path, required=True)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    report = audit(a.current_root, a.v1_root, a.hydra_root, a.hydra_workflow, None)
    rendered = json.dumps(report, indent=2, sort_keys=True)
    if a.output:
        a.output.parent.mkdir(parents=True, exist_ok=True)
        a.output.write_text(rendered + "\\n", encoding="utf-8")
    print(rendered)
    return 0 if report["result"] == "PASS" else 2

if __name__ == "__main__":
    raise SystemExit(main())
