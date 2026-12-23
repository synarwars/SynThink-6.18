#!/usr/bin/env python3
"""Verify Qualcomm KGSL objects were compiled and archived by Kbuild."""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
archive = root / "out/drivers/gpu/kgsl/built-in.a"
llvm_ar = sys.argv[1] if len(sys.argv) > 1 else "llvm-ar"
llvm_nm = sys.argv[2] if len(sys.argv) > 2 else "llvm-nm"

if not archive.is_file() or archive.stat().st_size == 0:
    raise SystemExit(f"FAIL: KGSL archive missing or empty: {archive}")

members = subprocess.check_output([llvm_ar, "t", str(archive)], text=True).splitlines()
print(f"KGSL built-in.a members: {len(members)}")
for member in members:
    print(f"  {member}")
# The pinned Qualcomm KGSL tree uses obj-y entries, not one
# msm_kgsl.o composite. llvm-ar may print full paths, so compare basenames.
member_names = {Path(member).name for member in members}
required_objects = {
    "kgsl.o",
    "adreno.o",
    "adreno_a6xx.o",
    "adreno_a6xx_gmu.o",
    "adreno_sysfs.o",
}
missing = sorted(required_objects - member_names)
if missing:
    raise SystemExit(
        "FAIL: required Qualcomm KGSL objects are missing from built-in.a: "
        + ", ".join(missing)
    )
print("PASS: required KGSL core, Adreno 630, GMU, and sysfs objects are archived.")

symbols = subprocess.check_output(
    [llvm_nm, "--defined-only", str(archive)], text=True, errors="replace"
).splitlines()
kgsl_symbols = [line for line in symbols if line.strip() and "kgsl" in line.lower()]
print(f"KGSL-defined symbols in archive: {len(kgsl_symbols)}")
for symbol in kgsl_symbols[:30]:
    print("  " + symbol)
if len(kgsl_symbols) < 20:
    raise SystemExit("FAIL: KGSL composite archive has too few defined KGSL symbols")

print("PASS: Qualcomm KGSL object set compiled and archived. This does not validate vmlinux linking or device boot.")
