#!/usr/bin/env python3
"""Validate captured on-device Android boot-to-home evidence (read-only)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED_FILES = (
    "getprop.txt", "uname.txt", "activity.txt", "home-resolver.txt",
    "surfaceflinger.txt", "display-stack.txt", "drm-connectors.txt", "backlight.txt", "logcat.txt", "dmesg.txt", "input-devices.txt",
)


class RuntimeEvidenceError(ValueError):
    pass


def read_evidence(directory: Path) -> dict[str, str]:
    result = {}
    for name in REQUIRED_FILES:
        path = directory / name
        if not path.is_file():
            raise RuntimeEvidenceError(f"missing required evidence file: {name}")
        data = path.read_text(encoding="utf-8", errors="replace")
        if not data.strip():
            raise RuntimeEvidenceError(f"evidence file is empty: {name}")
        result[name] = data
    return result


def prop(data: str, name: str) -> str | None:
    match = re.search(r"^\[" + re.escape(name) + r"\]:\s*\[(.*?)\]\s*$", data, re.M)
    return match.group(1) if match else None


def resumed_component(activity: str) -> str | None:
    patterns = (
        r"(?:mResumedActivity|topResumedActivity)\s*[:=]\s*[^\n]*?([A-Za-z0-9_.]+/[A-Za-z0-9_.$]+)",
        r"ResumedActivity[^\n]*?([A-Za-z0-9_.]+/[A-Za-z0-9_.$]+)",
    )
    for pattern in patterns:
        match = re.search(pattern, activity)
        if match:
            return match.group(1)
    return None


def verify_runtime_evidence(evidence: dict[str, str]) -> dict:
    missing = set(REQUIRED_FILES) - set(evidence)
    if missing:
        raise RuntimeEvidenceError(f"missing evidence keys: {sorted(missing)}")

    properties = evidence["getprop.txt"]
    device = prop(properties, "ro.product.device") or prop(properties, "ro.build.product")
    if device != "beryllium":
        raise RuntimeEvidenceError(f"device must identify as beryllium, got {device!r}")

    kernel = evidence["uname.txt"].strip()
    if not re.search(r"\b6\.18\.70(?:[-+.\s]|$)", kernel):
        raise RuntimeEvidenceError(f"running kernel must be 6.18.70, got {kernel!r}")

    # Keep boot-to-HOME acceptance independent from GPU acceleration. The
    # kernel config includes built-in KGSL, while the installer sets
    # msm.skip_gpu=1 so DRM MSM does not claim the shared Adreno node.
    # KGSL probe, firmware and vendor ABI are evaluated by a separate gate.

    boot_completed = prop(properties, "sys.boot_completed")
    surfaceflinger_state = prop(properties, "init.svc.surfaceflinger")
    bootanim_state = prop(properties, "init.svc.bootanim")
    if boot_completed != "1":
        raise RuntimeEvidenceError(f"sys.boot_completed must be 1, got {boot_completed!r}")
    if surfaceflinger_state != "running":
        raise RuntimeEvidenceError(
            f"init.svc.surfaceflinger must be running, got {surfaceflinger_state!r}"
        )
    if bootanim_state != "stopped":
        raise RuntimeEvidenceError(
            f"init.svc.bootanim must be stopped after boot, got {bootanim_state!r}"
        )
    if not re.search(r"bootanimation|BootAnimation", evidence["logcat.txt"], re.I):
        raise RuntimeEvidenceError("logcat contains no BootAnimation/bootanimation evidence")
    if not re.search(r"(?:BootAnimation|bootanimation).*(?:done|finished|complete)|boot animation (?:done|finished|complete)", evidence["logcat.txt"], re.I):
        raise RuntimeEvidenceError("logcat does not prove BootAnimation completed")

    resolved = re.search(
        r"(?m)^\s*([A-Za-z0-9_.]+/[A-Za-z0-9_.$]+)\s*$",
        evidence["home-resolver.txt"],
    )
    if not resolved:
        raise RuntimeEvidenceError("home-resolver.txt has no resolved HOME component")
    expected_home = resolved.group(1)
    resumed = resumed_component(evidence["activity.txt"])
    if not resumed:
        raise RuntimeEvidenceError("activity.txt has no resumed/top-resumed activity")
    if resumed != expected_home:
        raise RuntimeEvidenceError(
            f"foreground activity {resumed!r} does not match resolved HOME {expected_home!r}"
        )

    if not re.search(r"Display\s+[0-9]|Display\s+\{", evidence["surfaceflinger.txt"], re.I):
        raise RuntimeEvidenceError("SurfaceFlinger dump has no recognizable display entry")
    if not re.search(r"state\s*=\s*ON|isConnected\s*=\s*1|connected\s*[:=]\s*true", evidence["surfaceflinger.txt"], re.I):
        raise RuntimeEvidenceError("SurfaceFlinger display is not proven active/connected")
    connectors = evidence["drm-connectors.txt"]
    if not re.search(r"(?s)connector=card[0-9]+-DSI-[0-9]+.*?status=connected", connectors, re.I):
        raise RuntimeEvidenceError("no connected Beryllium DSI DRM connector is proven")
    if not re.search(r"(?s)connector=card[0-9]+-DSI-[0-9]+.*?mode=1080x2246(?:[-@].*)?$", connectors, re.I | re.M):
        raise RuntimeEvidenceError("connected DSI connector does not advertise the expected 1080x2246 panel mode")

    backlight = evidence["backlight.txt"]
    active_backlight = False
    for section in re.split(r"(?m)^backlight_device=", backlight)[1:]:
        values = dict(re.findall(r"(?m)^(brightness|actual_brightness|max_brightness|bl_power)=([0-9]+)\\s*$", section))
        try:
            brightness = int(values.get("brightness", "0"))
            maximum = int(values.get("max_brightness", "0"))
            actual = int(values.get("actual_brightness", str(brightness)))
            power = int(values.get("bl_power", "0"))
        except ValueError:
            continue
        if brightness > 0 and maximum > 0 and actual > 0 and power == 0:
            active_backlight = True
            break
    if not active_backlight:
        raise RuntimeEvidenceError("no active panel backlight with nonzero brightness/max_brightness and bl_power=0 is proven")

    display_stack = evidence["display-stack.txt"]
    if not re.search(r"hwcomposer[.]sdm845[.]so|graphics[.]composer", display_stack, re.I):
        raise RuntimeEvidenceError("display HAL/composer is not identified in display-stack.txt")
    if not re.search(r"gralloc[.]sdm845[.]so|graphics[.]allocator", display_stack, re.I):
        raise RuntimeEvidenceError("display allocator/gralloc is not identified in display-stack.txt")
    if not re.search(
        r"touch|NVT|FTS|Goodix|ABS_MT_POSITION_[XY]",
        evidence["input-devices.txt"],
        re.I,
    ):
        raise RuntimeEvidenceError("input-device evidence does not identify a touchscreen")

    fatal = re.search(
        r"Kernel panic - not syncing|BUG: unable to handle|Oops:\s|"
        r"watchdog bite|Unable to handle kernel",
        evidence["dmesg.txt"],
        re.I,
    )
    if fatal:
        raise RuntimeEvidenceError(f"fatal kernel diagnostic found: {fatal.group(0)!r}")

    return {
        "result": "PASS",
        "checks": {
            "device": device,
            "running_kernel": kernel,
            "android_boot_completed": boot_completed,
            "surfaceflinger": surfaceflinger_state,
            "bootanimation_observed_and_stopped": True,
            "resolved_home_component": expected_home,
            "resumed_home_component": resumed,
            "display_dump_present": True,
            "dsi_connector_connected": True,
            "dsi_mode_1080x2246": True,
            "panel_backlight_active": True,
            "vendor_display_hal_and_allocator_identified": True,
            "touchscreen_identified": True,
            "fatal_kernel_diagnostic_found": False,
        },
        "limitations": [
            "Evidence is user-captured text; this validator does not connect to or boot a phone.",
            "A passing report supports that the captured session reached Android HOME; it does not prove long-term stability or certify a flash package.",
            "KGSL/vendor GPU acceleration is deliberately evaluated by a separate gate and is not implied by boot-to-HOME PASS.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence_dir", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = verify_runtime_evidence(read_evidence(args.evidence_dir))
    except (OSError, RuntimeEvidenceError) as exc:
        result = {"result": "BLOCKED", "error": str(exc)}
        code = 2
    else:
        code = 0
    rendered = json.dumps(result, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
