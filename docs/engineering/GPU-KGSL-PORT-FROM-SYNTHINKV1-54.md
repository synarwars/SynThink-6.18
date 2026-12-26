# Beryllium GPU/KGSL port — SynThinkV1-5.4 reference

Date: 2026-12-26
Target: Linux 6.18, POCO F1 / Beryllium / SDM845 / Adreno 630
Target branch: main

## Correct source identified

The user-provided reference is `synarwars/SynThinkV1-5.4`, not `synarwars/SynThink-5.4`.

The known-booting source tree contains the Qualcomm vendor KGSL driver at:
`drivers/gpu/msm/`

The directory listing on the reference main branch contains 105 files, approximately 2.32 MB. It includes the KGSL core, memory manager, IOMMU, power control/scaling, Adreno A6xx, GMU, HFI, scheduler, ringbuffer, register definitions, tracepoints, Kconfig and Makefile. This is the correct source family to inspect for a Beryllium/A630 downstream KGSL port.

Key source files include:
- `Kconfig`, `Makefile`
- `kgsl.c`, `kgsl_device.h`, `kgsl_mmu.c`, `kgsl_iommu.c`
- `kgsl_pwrctrl.c`, `kgsl_pwrscale.c`, `kgsl_sharedmem.c`
- `adreno.c`, `adreno_a6xx.c`, `adreno_a6xx_gmu.c`, `adreno_a6xx_hfi.c`
- `a6xx_reg.h`, `adreno-gpulist.h`

## Current 6.18 integration state discovered

The 6.18 repository currently has a git submodule at `drivers/gpu/kgsl`, pinned to `qualcomm-linux/kgsl` commit `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473`. It is not a normal in-tree directory. Its integration workflow is `.github/workflows/kgsl-sdm845-link-check.yml`; the preparation script is `scripts/synthink/prepare_kgsl_in_tree.py`.

That existing workflow was designed to prepare the pinned newer KGSL submodule for an in-tree Linux 6.18 compile/link experiment, with compatibility edits for the CoreSight and UBWC APIs and A6xx symbol namespace collisions. It is a different source revision from the requested proven SynThinkV1-5.4 `drivers/gpu/msm` tree.

The production config `arch/arm64/configs/synthink_beryllium.config` enables both KGSL and DRM MSM, and the AnyKernel installer sets `msm.skip_gpu=1` to keep DRM MSM from claiming the shared Adreno GPU node while retaining DPU/DSI display. The KGSL link workflow asserts the KGSL and DRM MSM symbols and compiles five Tianma DTBs.

## Critical correction to prior audit

The earlier statement that `drivers/gpu/kgsl` did not exist was imprecise: it is a gitlink/submodule, so the regular contents API does not return it as a directory. Removing the Kconfig and Makefile integration lines without migrating the submodule or porting a replacement breaks the current KGSL build integration. This must not be described as a completed KGSL removal/port.

## Porting constraints

The requested 5.4 vendor KGSL directory cannot safely be copied verbatim into Linux 6.18 and called a port. The 5.4 source uses vendor-kernel APIs and build assumptions; the current 6.18 candidate already required explicit 6.18 API adaptations even with the newer Qualcomm KGSL source. A correct migration must adapt and build the full driver, not just rename the directory or wire Kconfig.

Required work before declaring the port buildable:
1. Import the complete 105-file SynThinkV1-5.4 `drivers/gpu/msm` source into 6.18 as `drivers/gpu/msm`; remove the separate `drivers/gpu/kgsl` gitlink and its .gitmodules entry.
2. Rework top-level GPU Kconfig/Makefile and KGSL Kconfig/Makefile for in-tree built-in integration under the new path.
3. Port all 6.18 API incompatibilities across KGSL core, Adreno A6xx/GMU/HFI, IOMMU, devfreq/governor, CoreSight, UBWC, dma-buf/sync, and power management.
4. Ensure Beryllium DT resources and compatibles match the actual A630 KGSL driver; preserve one GPU owner. Do not allow DRM MSM Adreno and KGSL to bind the same GPU node simultaneously.
5. Verify firmware names/paths and GMU/ZAP/SQE availability, regulator/clock/interconnect/OPP/LLCC/OCMEM/IOMMU dependencies.
6. Compile/link full vmlinux and five DTBs; verify archive and final symbols. Then hardware acceptance must establish GPU probe, Android GPU HAL compatibility, bootanimation, and HOME. CI compile/link is not hardware boot proof.

## Status

- [x] Correct reference repository identified: SynThinkV1-5.4.
- [x] Correct source directory identified: `drivers/gpu/msm` (105 files).
- [x] Existing 6.18 submodule/workflow integration and its pinned revision identified.
- [x] Prior audit wording corrected here: current `drivers/gpu/kgsl` is a submodule gitlink, not an absent path.
- [ ] Complete 5.4 source import to 6.18 `drivers/gpu/msm`.
- [ ] Remove the old KGSL gitlink and .gitmodules entry after replacement exists.
- [ ] Port and compile all Linux 6.18 API differences.
- [ ] Validate single-owner Adreno binding and all Beryllium GPU dependencies.
- [ ] Run full CI compile/link and inspect logs/artifacts.
- [ ] Physical GPU probe, bootanimation and HOME acceptance.

No boot success or completed 6.18 driver port is claimed by this document.
