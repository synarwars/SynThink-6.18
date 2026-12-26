#!/usr/bin/env python3
"""Strict post-link evidence for the Qualcomm KGSL Beryllium production build."""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
out_dir = Path(sys.argv[3]) if len(sys.argv) > 3 else root / "out"
archive = out_dir / "drivers/gpu/msm/built-in.a"
vmlinux = out_dir / "vmlinux"
unstripped = out_dir / "vmlinux.unstripped"
system_map = out_dir / "System.map"
llvm_ar = sys.argv[1] if len(sys.argv) > 1 else "llvm-ar"
llvm_nm = sys.argv[2] if len(sys.argv) > 2 else "llvm-nm"

for path in (archive, vmlinux, system_map):
    if not path.is_file() or path.stat().st_size == 0:
        raise SystemExit(f"FAIL: required post-link evidence is missing/empty: {path}")
if unstripped.is_file() and unstripped.stat().st_size:
    print("Optional vmlinux.unstripped debug image is available.")
else:
    print("No separate vmlinux.unstripped file; checking the standard unstripped vmlinux and System.map.")

members = subprocess.check_output([llvm_ar, "t", str(archive)], text=True).splitlines()
print(f"KGSL built-in.a archive member count: {len(members)}")
print("KGSL built-in.a members:")
for member in members:
    print(f"  {member}")
if not members:
    raise SystemExit("FAIL: KGSL built-in.a is empty; CONFIG_QCOM_KGSL did not add objects")

kgsl_members = [m for m in members if "kgsl" in m.lower() or "adreno" in m.lower()]
print(f"KGSL/Adreno object member count: {len(kgsl_members)}")
if not kgsl_members:
    raise SystemExit("FAIL: archive has no KGSL/Adreno-named object members")

def find_symbols(path):
    output = subprocess.check_output(
        [llvm_nm, "--defined-only", str(path)], text=True, errors="replace"
    )
    return [line for line in output.splitlines() if "kgsl" in line.lower()]

symbols_by_file = {}
symbol_paths = [vmlinux]
if unstripped.is_file() and unstripped.stat().st_size:
    symbol_paths.insert(0, unstripped)
for path in symbol_paths:
    symbols_by_file[path.name] = find_symbols(path)
    print(f"KGSL-defined symbols in {path.name}: {len(symbols_by_file[path.name])}")
    for symbol in symbols_by_file[path.name][:40]:
        print(f"  {symbol}")

map_symbols = [
    line for line in system_map.read_text(encoding="utf-8", errors="replace").splitlines()
    if "kgsl" in line.lower()
]
print(f"KGSL entries in System.map: {len(map_symbols)}")
for symbol in map_symbols[:40]:
    print(f"  {symbol}")

if not any(symbols_by_file.values()) and not map_symbols:
    raise SystemExit(
        "FAIL: no KGSL-named defined symbols in vmlinux, vmlinux.unstripped, or System.map"
    )

print("PASS: KGSL/Adreno object members are archived and KGSL symbols are present in the final linked kernel.")
