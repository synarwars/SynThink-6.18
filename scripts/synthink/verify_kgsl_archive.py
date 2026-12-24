#!/usr/bin/env python3
"""Verify the pinned Qualcomm KGSL core and Adreno A6xx objects are built-in."""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
archive = root / "out/drivers/gpu/kgsl/built-in.a"
llvm_ar = sys.argv[1] if len(sys.argv) > 1 else "llvm-ar"
llvm_nm = sys.argv[2] if len(sys.argv) > 2 else "llvm-nm"

if not archive.is_file() or archive.stat().st_size == 0:
    raise SystemExit(f"FAIL: KGSL built-in archive missing or empty: {archive}")

members = subprocess.check_output([llvm_ar, "t", str(archive)], text=True).splitlines()
member_names = {Path(member).name for member in members}
print(f"KGSL built-in.a members: {len(members)}")
required = {
    "kgsl.o", "kgsl_bus.o", "kgsl_gmu_core.o", "kgsl_mmu.o",
    "kgsl_pwrctrl.o", "kgsl_pwrscale.o", "kgsl_sharedmem.o",
    "adreno.o", "adreno_a6xx.o", "adreno_a6xx_gmu.o",
    "adreno_a6xx_hfi.o", "adreno_a6xx_ringbuffer.o",
    "adreno_sysfs.o",
}
missing = sorted(required - member_names)
if missing:
    raise SystemExit(
        "FAIL: KGSL built-in archive is missing required SDM845/A630 objects: "
        + ", ".join(missing)
    )
print("PASS: KGSL core, A6xx, GMU, HFI, ringbuffer and sysfs objects are in built-in.a.")

symbols = subprocess.check_output(
    [llvm_nm, "--defined-only", str(archive)], text=True, errors="replace"
).splitlines()
kgsl_symbols = [line for line in symbols if line.strip() and "kgsl" in line.lower()]
print(f"KGSL-defined symbols in archive: {len(kgsl_symbols)}")
for symbol in kgsl_symbols[:30]:
    print("  " + symbol)
if len(kgsl_symbols) < 20:
    raise SystemExit("FAIL: KGSL archive has too few defined KGSL symbols")

print("PASS: Qualcomm KGSL/Adreno objects are archived as built-in kernel objects.")
print("LIMIT: final vmlinux symbols, DT binding, firmware probe and Android HAL still require separate validation.")
