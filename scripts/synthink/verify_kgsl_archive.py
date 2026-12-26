#!/usr/bin/env python3
"""Verify the downstream Qualcomm KGSL composite object is built into the kernel."""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
out_dir = Path(sys.argv[3]) if len(sys.argv) > 3 else root / "out"
archive = out_dir / "drivers/gpu/msm/built-in.a"
llvm_ar = sys.argv[1] if len(sys.argv) > 1 else "llvm-ar"
llvm_nm = sys.argv[2] if len(sys.argv) > 2 else "llvm-nm"
if not archive.is_file() or archive.stat().st_size == 0:
    raise SystemExit(f"FAIL: downstream KGSL built-in archive missing or empty: {archive}")
members = subprocess.check_output([llvm_ar, "t", str(archive)], text=True).splitlines()
print(f"Downstream KGSL built-in.a members: {members}")
if not any(Path(member).name == "msm_kgsl.o" for member in members):
    raise SystemExit("FAIL: msm_kgsl.o composite driver is absent from built-in.a")
symbols = subprocess.check_output([llvm_nm, "--defined-only", str(archive)], text=True, errors="replace").splitlines()
kgsl_symbols = [line for line in symbols if line.strip() and "kgsl" in line.lower()]
print(f"KGSL-defined symbols in archive: {len(kgsl_symbols)}")
for symbol in kgsl_symbols[:30]:
    print("  " + symbol)
if len(kgsl_symbols) < 20:
    raise SystemExit("FAIL: downstream KGSL archive has too few defined KGSL symbols")
print("PASS: SynThinkV1-5.4 downstream KGSL composite is built into the Linux 6.18 kernel.")
