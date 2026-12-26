#!/usr/bin/env python3
"""Validate the in-tree SynThinkV1-5.4 downstream KGSL + ION source import."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
KGSL = ROOT / "drivers/gpu/msm"
ION = ROOT / "drivers/staging/android/ion"

LEGACY_API_PATTERNS = {
    "from_timer": re.compile(r"\bfrom_timer\s*\("),
    "del_timer/del_timer_sync": re.compile(r"\bdel_timer(?:_sync)?\s*\("),
    "struct timespec": re.compile(r"\bstruct\s+timespec\b"),
    "getnstimeofday": re.compile(r"\bgetnstimeofday\s*\("),
    "get_seconds": re.compile(r"\bget_seconds\s*\("),
    "getboottime": re.compile(r"\bgetboottime\s*\("),
    "get_monotonic_boottime": re.compile(r"\bget_monotonic_boottime\s*\("),
    "getrawmonotonic": re.compile(r"\bgetrawmonotonic\s*\("),
    "do_gettimeofday": re.compile(r"\bdo_gettimeofday\s*\("),
    "ktime_to_timespec": re.compile(r"\bktime_to_timespec\s*\("),
    "nth_page": re.compile(r"\bnth_page\s*\("),
    "shrinker register/unregister": re.compile(r"\b(?:un)?register_shrinker\s*\("),
    "setup_timer/init_timer": re.compile(r"\b(?:setup_timer|init_timer)\s*\("),
    "of_fdt_get_ddrtype": re.compile(r"\bof_fdt_get_ddrtype\s*\("),
    "dma_buf_get_flags": re.compile(r"\bdma_buf_get_flags\s*\("),
    "set_dma_ops": re.compile(r"\bset_dma_ops\s*\("),
}

def find_legacy_api_uses():
    errors = []
    for source in sorted(KGSL.iterdir()):
        if not source.is_file() or source.suffix not in {".c", ".h", ".S", ".s"}:
            continue
        content = source.read_text(encoding="utf-8", errors="replace")
        content = re.sub(r"/\*.*?\*/|//[^\n]*", "", content, flags=re.S)
        for line_number, line in enumerate(content.splitlines(), 1):
            for api, pattern in LEGACY_API_PATTERNS.items():
                if pattern.search(line):
                    errors.append(f"{source.name}:{line_number}: {api}")
    return errors


def main():
    kgsl_files = list(KGSL.iterdir()) if KGSL.is_dir() else []
    if len(kgsl_files) != 105:
        raise SystemExit(f"Expected all 105 SynThinkV1-5.4 KGSL source files, found {len(kgsl_files)}")
    required = [
        "Kconfig", "Makefile", "kgsl.c", "kgsl_iommu.c", "kgsl_pwrctrl.c",
        "kgsl_sharedmem.c", "adreno.c", "adreno_a6xx.c",
        "adreno_a6xx_gmu.c", "adreno_a6xx_hfi.c", "adreno_a6xx_preempt.c",
    ]
    missing = [name for name in required if not (KGSL / name).is_file()]
    if missing:
        raise SystemExit("Downstream KGSL source incomplete: " + ", ".join(missing))
    ion_required = [
        ION / "ion.c", ION / "ion_buffer.c", ION / "ion_dma_buf.c",
        ION / "heaps/msm_ion.c", ION / "heaps/msm_ion_dma_buf.c",
        ION / "heaps/ion_msm_system_heap.c",
    ]
    missing = [str(p.relative_to(ROOT)) for p in ion_required if not p.is_file()]
    if missing:
        raise SystemExit("Legacy ION dependency import incomplete: " + ", ".join(missing))
    checks = {
        ROOT / "include/linux/msm_kgsl.h": True,
        ROOT / "include/uapi/linux/msm_kgsl.h": True,
        ROOT / "include/linux/ion.h": True,
        ROOT / "include/linux/msm_ion.h": True,
        ROOT / "include/uapi/linux/ion.h": True,
        ROOT / "include/uapi/linux/msm_ion.h": True,
    }
    missing = [str(p.relative_to(ROOT)) for p in checks if not p.is_file()]
    if missing:
        raise SystemExit("Public KGSL/ION headers missing: " + ", ".join(missing))
    gpu_kconfig = (ROOT / "drivers/gpu/Kconfig").read_text()
    gpu_makefile = (ROOT / "drivers/gpu/Makefile").read_text()
    staging_kconfig = (ROOT / "drivers/staging/Kconfig").read_text()
    staging_makefile = (ROOT / "drivers/staging/Makefile").read_text()
    if 'source "drivers/gpu/msm/Kconfig"' not in gpu_kconfig:
        raise SystemExit("drivers/gpu/Kconfig does not source downstream KGSL Kconfig")
    if "obj-$(CONFIG_QCOM_KGSL)" not in gpu_makefile or "+= msm/" not in gpu_makefile:
        raise SystemExit("drivers/gpu/Makefile does not build downstream KGSL")
    if 'source "drivers/staging/android/ion/Kconfig"' not in staging_kconfig:
        raise SystemExit("drivers/staging/Kconfig does not source legacy ION Kconfig")
    if "obj-$(CONFIG_ION)" not in staging_makefile:
        raise SystemExit("drivers/staging/Makefile does not build legacy ION")
    legacy = find_legacy_api_uses()
    if legacy:
        raise SystemExit("Removed Linux 6.18 KGSL APIs remain:\n  " + "\n  ".join(legacy))
    ringbuffer_h = (KGSL / "adreno_ringbuffer.h").read_text()
    ringbuffer_c = (KGSL / "adreno_ringbuffer.c").read_text()
    if "struct timespec64 utime;" not in ringbuffer_h:
        raise SystemExit("KGSL submit timestamp must use struct timespec64 on Linux 6.18")
    if "ktime_get_real_ts64(&time->utime);" not in ringbuffer_c:
        raise SystemExit("KGSL submit timestamp must use ktime_get_real_ts64()")
    if "struct timespec utime;" in ringbuffer_h or "getnstimeofday(" in ringbuffer_c:
        raise SystemExit("Legacy KGSL wall-clock time API remains; Linux 6.18 requires timespec64")
    if (ROOT / "drivers/gpu/kgsl").exists():
        raise SystemExit("Obsolete upstream KGSL gitlink/path must not coexist with downstream drivers/gpu/msm")
    print("PASS: 105 downstream KGSL files, legacy ION core/heaps, public UAPI, Kconfig and Kbuild wiring are present.")
    print("PASS: no removed timer, timekeeping, shrinker, PFN, DMA-BUF or DDR-type APIs remain in KGSL source.")
    print("LIMIT: Linux 6.18 compile/runtime compatibility is validated by the build and device, not by this source-presence check.")

if __name__ == "__main__":
    main()
