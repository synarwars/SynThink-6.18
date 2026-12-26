#!/usr/bin/env python3
"""Validate the in-tree SynThinkV1-5.4 downstream KGSL + ION source import."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KGSL = ROOT / "drivers/gpu/msm"
ION = ROOT / "drivers/staging/android/ion"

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
    print("LIMIT: Linux 6.18 compile/runtime compatibility is validated by the build and device, not by this source-presence check.")

if __name__ == "__main__":
    main()
