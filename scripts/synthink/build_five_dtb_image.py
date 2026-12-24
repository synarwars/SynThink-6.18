#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Build a Qualcomm appended-DTB Image.gz-dtb containing all five Beryllium boards."""
from __future__ import annotations
import argparse
import gzip
import struct
import subprocess
from pathlib import Path

BOARDS = [
    ("p0-v2", 60, 131072),
    ("p0-v2.1", 60, 131073),
    ("p1-v2.1", 61, 131073),
    ("p2-v2.1", 62, 131073),
    ("mp-v2.1", 69, 131073),
]
NVT = {
    "p0-v2": "sdm845-xiaomi-beryllium-p0-v2-tianma.dtb",
    "p0-v2.1": "sdm845-xiaomi-beryllium-p0-v2.1-tianma.dtb",
    "p1-v2.1": "sdm845-xiaomi-beryllium-p1-v2.1-tianma.dtb",
    "p2-v2.1": "sdm845-xiaomi-beryllium-p2-v2.1-tianma.dtb",
    "mp-v2.1": "sdm845-xiaomi-beryllium-mp-v2.1-tianma.dtb",
}
FTS = {
    "p0-v2": "sdm845-xiaomi-beryllium-p0-v2-ebbg.dtb",
    "p0-v2.1": "sdm845-xiaomi-beryllium-p0-v2-1-ebbg.dtb",
    "p1-v2.1": "sdm845-xiaomi-beryllium-p1-v2-1-ebbg.dtb",
    "p2-v2.1": "sdm845-xiaomi-beryllium-p2-v2-1-ebbg.dtb",
    "mp-v2.1": "sdm845-xiaomi-beryllium-mp-v2-1-ebbg.dtb",
}

def fdt_prop(path: Path, node: str, prop: str, kind: str = "u") -> list[str]:
    return subprocess.check_output(["fdtget", "-t", kind, str(path), node, prop], text=True).split()

def validate_dtb(path: Path, panel: str, board_id: int, msm_rev: int) -> None:
    raw = path.read_bytes()
    if len(raw) < 40 or raw[:4] != bytes.fromhex("d00dfeed"):
        raise SystemExit(f"{path}: invalid FDT magic")
    total = struct.unpack(">I", raw[4:8])[0]
    if total < 40 or total > len(raw):
        raise SystemExit(f"{path}: invalid FDT totalsize {total}")
    compatible = fdt_prop(path, "/", "compatible", "s")
    if "xiaomi,beryllium" not in compatible:
        raise SystemExit(f"{path}: not a Beryllium DTB: {compatible}")
    ids = fdt_prop(path, "/", "qcom,board-id")
    msm = fdt_prop(path, "/", "qcom,msm-id")
    if int(ids[0]) != board_id or int(msm[1]) != msm_rev:
        raise SystemExit(f"{path}: wrong board/MSM ID: board={ids}, msm={msm}")
    # The built-in Qualcomm KGSL driver cannot safely rely on SoC-info fallback
    # for this board. Match the chip ID carried by the known-good Beryllium DTB.
    gpu_chipid = fdt_prop(path, "/soc@0/gpu@5000000", "qcom,chipid", "x")
    if len(gpu_chipid) != 1 or int(gpu_chipid[0], 16) != 0x06030001:
        raise SystemExit(f"{path}: missing/wrong Adreno 630 KGSL chip ID: {gpu_chipid}")
    dts = subprocess.check_output(["dtc", "-I", "dtb", "-O", "dts", str(path)], text=True)
    required = ("tianma,fhd-video", "novatek,NVT-ts") if panel == "nvt" else ("ebbg,ft8719", "focaltech,ft8719")
    for token in required:
        if token not in dts:
            raise SystemExit(f"{path}: missing required {panel} binding {token}")
    print(f"PASS {panel}: {path.name}, board={board_id}, msm_revision={msm_rev}, size={total}")

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kernel_gz", type=Path)
    ap.add_argument("dtb_dir", type=Path)
    ap.add_argument("panel", choices=("nvt", "fts"))
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    if not args.kernel_gz.is_file() or args.kernel_gz.stat().st_size == 0:
        raise SystemExit("missing compressed kernel Image.gz")
    mapping = NVT if args.panel == "nvt" else FTS
    payloads = []
    for name, board, rev in BOARDS:
        dtb = args.dtb_dir / mapping[name]
        if not dtb.is_file():
            raise SystemExit(f"missing required DTB: {dtb}")
        validate_dtb(dtb, args.panel, board, rev)
        dtb_data = dtb.read_bytes()
        total = struct.unpack(">I", dtb_data[4:8])[0]
        payloads.append(dtb_data[:total])
    # Match the Qualcomm ARM64 appended-DTB convention used by the NGK and
    # Chimera kernel build rules: Image.gz followed by all board DTBs in order.
    image = args.kernel_gz.read_bytes() + b"".join(payloads)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(image)
    with args.output.open("rb") as stream:
        dec = __import__("zlib").decompressobj(31)
        dec.decompress(stream.read())
        dtb_tail = dec.unused_data
    offset = 0
    count = 0
    while offset < len(dtb_tail):
        if dtb_tail[offset:offset+4] != bytes.fromhex("d00dfeed"):
            raise SystemExit(f"invalid DTB magic at appended offset {offset}")
        size = struct.unpack(">I", dtb_tail[offset+4:offset+8])[0]
        if size < 40 or offset + size > len(dtb_tail):
            raise SystemExit(f"invalid appended DTB size {size} at offset {offset}")
        offset += size
        count += 1
    if count != 5 or offset != len(dtb_tail):
        raise SystemExit(f"expected exactly five concatenated DTBs, found {count}")
    print(f"PASS: {args.output} contains one gzip kernel plus exactly five {args.panel.upper()} DTBs ({len(dtb_tail)} bytes)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
