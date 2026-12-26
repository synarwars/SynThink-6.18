# Beryllium 6.18 black-screen re-audit — 2026-12-26

Target: POCO F1 / Beryllium / SDM845, Android 13 Arrow-v13.1-beryllium-EXTENDED, user-confirmed SYSTEM_EXT layout.
Active repository: `synarwars/SynThink-6.18`, branch `main` only.

## Reproduced repository evidence

- [x] SynThink-5.4 reference build #203, run `49801762133`, commit `b13acb2bfba06f4166d4494651bc38e3c5e12a2a`, completed successfully for both NVT and FTS matrix jobs.
- [x] SynThink-5.4 #203 starts from the released 5.4.302 Hydra/Beryllium source archive and `vendor/hydra_defconfig`; it selects exactly one touchscreen controller per build, preserves the stock Tianma DSI panel, builds `Image.gz-dtb` plus all five Beryllium DTBs, verifies the five FDTs are appended, and packages the result as an AnyKernel3 ZIP with `KERNEL=Image.gz-dtb`.
- [x] SynThinkV1-5.4 main build #52, run `50405622517`, commit `e55932f48699ce2d5a264a1084482bc0841d58eb`, completed successfully. Its workflow likewise builds the kernel and packages a flashable ZIP; this is independent compile/package evidence.
- [x] SynThink-6.18 recovery ZIP build #509, run `51808844214`, commit `fad691310c5f5976b786516a76470d8bf67e1c30`, completed successfully.
- [x] SynThink-6.18 ZIP acceptance audit #501, run `51812932525`, commit `e5808eea7810dd975f7ed6fb53beafa4d1743483`, completed successfully. It verifies one ZIP and five appended board DTBs only; it is not a device boot test.

## Important difference between the known-booting 5.4 path and current 6.18

- 5.4 uses the downstream Qualcomm `techpack/display` / MDSS display stack and its Beryllium vendor DTS, with the original stock Hydra defconfig as its base.
- 6.18 uses upstream DRM MSM / DPU / DSI / 10nm PHY and a new NT36672A DRM panel driver. Static source parity is not equivalent to the 5.4 runtime display implementation.
- Both 5.4 and 6.18 package an `Image.gz-dtb` payload for AnyKernel3. The 5.4 log explicitly confirms the five board DTBs are concatenated into that payload. The 6.18 #509 workflow builds five Tianma/NVT board DTBs and creates a single NVT ZIP with one `Image.gz-dtb`; no separate dtb folder or five ZIPs are used.
- The 6.18 installer writes to the A-only `boot` partition, invokes `dump_boot`, patches `msm.skip_gpu=1`, verifies the argument in the split image, and then calls `write_boot`. The ZIP audit does not prove that the installed boot image boots.
- User's SYSTEM_EXT layout is not the display driver or DSI panel path. A failure after the POCO splash points first to kernel handoff/display initialization or early Android boot; SYSTEM_EXT remains relevant to later Android mount/first-stage fstab validation, not to panel command tables.

## Concrete display risk found

- [x] The 6.18 source parity checker enforces 5.4 geometry and porches (1080x2246; HFP/HBP/HPW 40/44/20; VFP/VBP/VPW 15/8/2) and matches the Tianma DSI on/off command payloads against both 5.4 trees.
- [x] The same checker explicitly leaves a pixel-clock mismatch unresolved: the user's stock ROM diagnostic reported mode clock `147160`, while the current 6.18 NT36672A DRM mode is `161331`. The checker prints REVIEW instead of failing the build. Therefore the successful #509 build/ZIP audit did not close this display risk.
- [x] The 6.18 display-handoff checker statically verifies DPU splash scanout line-counter sampling, timing-engine stop/drain before display IOMMU attach, SDM845 DSI0 clocks/PLL/PHY, enabled WLED/backlight, and panel endpoint. This is source-order/static validation, not evidence that the panel lights on the device.
- [ ] Reconcile the exact DRM mode clock and complete mode against the stock live mode before treating the Tianma panel path as ready. Do not simply substitute 147160 without validating porch totals, refresh rate, byte clock, lane rate, and PLL calculations.
- [ ] Compare the complete 5.4 panel power/reset sequence, bias regulator voltages, WLED handoff, DSI lane/clock mode and panel init delays with the 6.18 DRM panel prepare/unprepare path. The downstream 5.4 MDSS implementation and upstream 6.18 DRM panel driver are not interchangeable.
- [ ] Verify the exact board DTB selected by the bootloader/boot image. Five appended DTBs and a passing board-ID validator do not prove which FDT the device actually boots.
- [ ] Verify runtime DPU/DSI/PHY/PLL/GDSC/backlight and splash handoff on hardware. The DPU line-counter check must not be described as a physical display test.
- [ ] Verify the actual boot image after AnyKernel3 installation: boot header, ramdisk preservation, DTB selection, cmdline/bootconfig and vbmeta behavior. Build ZIP success is not proof of correct installed image.
- [ ] Capture early boot evidence (pstore/ramoops, UART or recovery-side logs) for the black-screen attempt. No physical runtime log in this audit identifies the first failing driver.

## Current conclusion

The present evidence does **not** establish that SYSTEM_EXT is the cause. The strongest source-level display lead is the unresolved stock-vs-DRM pixel-clock/mode mismatch plus the fundamental transition from downstream MDSS (5.4) to upstream DPU/DSI (6.18). The 6.18 #509 build and #501 ZIP audit passing cannot clear either risk. Do not call this boot-fixed and do not claim bootanimation/HOME until device evidence confirms both.


## DTB identity parity correction — 2026-12-26

A direct comparison was made against the boot-confirmed SynThinkV1-5.4 source:
- Its five Beryllium board DTS files set the board ID (including MP v2.1 = <69 0>) and preserve the stock root compatible list, but do not define a root qcom,msm-id property.
- The 6.18 port had introduced qcom,msm-id values (<321 0x20000/0x20001>) on all ten NVT/FTS board DTS files. Those values were not present in the known-booting 5.4 reference and were not supported by device-captured evidence.
- Corrective change: remove the added qcom,msm-id property from all ten 6.18 board DTS files; retain each board's known 5.4 board ID and SoC-revision-specific GCC compatible.
- The board-revision source checker and compiled-DTB validator now explicitly reject reintroduction of this non-baseline root property and validate the board ID independently.

This is a source-parity correction, not a boot-success claim. The actual bootloader-selected FDT and physical boot-to-HOME still require device evidence.


## MSM-ID correction and universal recovery target — 2026-12-26

The failed CI logs exposed an incorrect earlier assumption: the boot-confirmed SynThinkV1-5.4 Beryllium board DTS files inherit qcom,msm-id from the SDM845 SoC revision include. The exact known-good tuples are:
- P0 v2: <321 0x20000>
- P0 v2.1, P1 v2.1, P2 v2.1, MP v2.1: <321 0x20001>

The 6.18 common DTSI initially supplied v2.1 for every board, which made P0 v2 incorrect. The board DTS files now explicitly override the inherited MSM ID to the exact per-revision 5.4 value. The compiled-DTB validator checks both board ID and the two-cell MSM ID; the source checker checks those exact values in all NVT and FTS board DTS files.

Recovery packaging decision: use one universal Beryllium AnyKernel3 ZIP for both SYSTEM_EXT and dynamic-partition ROMs. The kernel installer writes only the A-only boot partition and does not mount or modify system, system_ext, vendor, or super. Separate ROM-layout ZIPs would add no valid distinction to this boot-only operation. The package prints this boundary during installation.

This is source and packaging correction only. CI must pass, and device boot-to-bootanimation/HOME remains unverified.


## GPU tree integrity and KGSL reference cleanup — 2026-12-26

A direct repository-path audit found an inconsistent partial KGSL integration:
- `drivers/gpu/Kconfig` sourced `drivers/gpu/kgsl/Kconfig`, but that path does not exist in the current main tree (GitHub contents API returned NOT_FOUND).
- `drivers/gpu/Makefile` conditionally descended into `drivers/gpu/kgsl/`, but that directory also does not exist.
- This is a dangling Kconfig/Makefile integration, not a complete KGSL implementation. Leaving it in place makes the GPU tree internally inconsistent and can break configuration/build processing depending on the config path.
- Corrective cleanup: remove the nonexistent KGSL Kconfig source and Makefile descent. Keep the existing upstream `drivers/gpu/drm/msm/` implementation intact; do not rename it to `drivers/gpu/msm` or pretend it is a downstream KGSL replacement.

## Porting boundary — known-booting 5.4 reference

The known-booting SynThink 5.4 source uses the downstream Qualcomm GPU stack, while this 6.18 tree contains upstream DRM MSM (Adreno + DPU/DSI) and does not contain a `drivers/gpu/kgsl/` or `drivers/gpu/msm/` subtree. The attempted direct fetches of those paths in `synarwars/SynThink-5.4` returned NOT_FOUND, so no source-level port from that repository has been made or claimed. A safe GPU-stack replacement still requires a real, accessible reference subtree and a compatibility plan for Android KGSL userspace, firmware, GMU, memory management, IOMMU, devfreq, and device nodes. Removing the broken references above does not establish that Android GPU acceleration works.

## Status

- [x] Remove dangling KGSL Kconfig/Makefile references to a directory absent from main.
- [x] Preserve upstream DRM MSM/DPU/DSI source; no speculative deletion or blind driver copy.
- [ ] Obtain and inspect the exact boot-proven source subtree before porting any Qualcomm downstream GPU code.
- [ ] Verify final config selects the intended SDM845 DRM MSM + DPU + DSI + 10nm PHY path.
- [ ] Validate GPU firmware/GMU, IOMMU, power domains, OPP/devfreq, and Android userspace compatibility.
- [ ] Build and package after the cleanup; hardware boot and GPU acceleration remain unverified.


## Corrected reference: SynThinkV1-5.4 (not SynThink-5.4) — 2026-12-26

The authoritative known-booting reference is `https://github.com/synarwars/SynThinkV1-5.4`. Earlier audit notes incorrectly stated that `drivers/gpu/msm` was not present because the wrong 5.4 repository was queried. That conclusion is superseded by this section.

### Verified source facts

- `drivers/gpu/msm/Kconfig` defines `CONFIG_QCOM_KGSL` and the Adreno devfreq governors.
- `drivers/gpu/msm/Makefile` builds the downstream Qualcomm KGSL stack: KGSL core, bus, draw objects, events, GMU core, ioctl, MMU, pool, power control/scaling, shared memory, snapshots, timelines, tracing, Adreno generations including A6xx, GMU/HFI, preemption, dispatch, ringbuffer, and related objects.
- `arch/arm64/configs/vendor/synthink_defconfig` enables `CONFIG_QCOM_KGSL=y`, `CONFIG_QCOM_KGSL_A630_LEGACY_SQE=y`, `CONFIG_DEVFREQ_GOV_QCOM_ADRENO_TZ=y`, `CONFIG_QCOM_ADRENO_DEFAULT_GOVERNOR="msm-adreno-tz"`, `CONFIG_DRM_MSM=y`, `CONFIG_DRM_MSM_DSI=y`, `CONFIG_DRM_MSM_DSI_10NM_PHY=y`, `CONFIG_ION=y`, `CONFIG_ION_MSM_HEAPS=y`, and Qualcomm subsystem/SMEM/RPMh support.
- Therefore the known-booting design uses **KGSL and DRM MSM together**. KGSL is the Android Adreno compute/rendering interface; DRM MSM + DPU/DSI is the display pipeline. Replacing one with the other is incorrect.

### Porting consequences for Linux 6.18

The 6.18 tree currently has upstream `drivers/gpu/drm/msm`, including Adreno, DPU, DSI and the SDM845 10nm PHY, but it does not have the downstream `drivers/gpu/msm` KGSL subtree or the full 5.4 ION/KGSL dependency set. A real port must account for all KGSL C sources and private headers, public KGSL UAPI, ION/DMA-BUF memory compatibility, SMMU/IOMMU, GMU firmware and resources, RPMh/LLCC/interconnect, devfreq/governors, subsystem restart, tracing, debugfs, and the exact SDM845 DT bindings. It must be adapted to 6.18 APIs; copying the 5.4 directory verbatim is not a valid port and is expected to fail due kernel API drift.

### Status correction

- [x] Located the correct known-booting SynThinkV1-5.4 source tree and its actual `drivers/gpu/msm` KGSL implementation.
- [x] Confirmed the known-booting 5.4 defconfig enables KGSL + DRM MSM + DSI 10nm + ION together.
- [x] Kept upstream DRM MSM in 6.18; it remains the display driver and must not be deleted as part of KGSL integration.
- [ ] Port all KGSL source and UAPI to 6.18 with API adaptations and compile-time fixes.
- [ ] Port/replace the required ION heaps and validate DMA-BUF ABI used by this Android 13 vendor userspace.
- [ ] Reconcile KGSL A630/GMU firmware names, DT resources, power domains, clocks, interconnect, LLCC and IOMMU against Beryllium's vendor configuration.
- [ ] Enable KGSL only after the full source and dependencies compile and probe cleanly; do not set a config symbol that has no implementation.
- [ ] Reconcile the 6.18 NT36672A panel sequence and display timings against the boot-proven 5.4 display path; do not assume the existing upstream panel driver is equivalent.
- [ ] Build, validate the single five-DTB flashable package, and obtain physical bootanimation + homescreen confirmation.

No hardware boot success is claimed. The 6.18 black-screen issue remains unresolved until the complete display and early userspace handoff work on-device.


## Display handoff audit follow-up — 2026-12-26

The five Tianma revision DTS files currently listed by `arch/arm64/boot/dts/qcom/Makefile` all include the common Beryllium DTSI and explicitly set `&display_panel { compatible = "tianma,fhd-video", "novatek,nt36672a"; status = "okay"; } `. The common DTSI supplies the panel with `vddio-supply = <&vreg_l14a_1p8>`, LAB/IBB bias rails, WLED backlight, reset GPIO TLMM6 active-low, and four DSI data lanes. The common node is disabled by default but is enabled by each Tianma revision DTS; the EBBG variants select `ebbg,ft8719` instead. This means the Tianma status/compatible path is present in all five listed Tianma DTS sources, but compiled-DTB verification remains required.

The current upstream NT36672A panel driver uses a 161331 kHz mode with H timings 1080/1120/1140/1184 and V timings 2246/2261/2263/2271, RGB888, four lanes, video burst, HSE and non-continuous clock. It bulk-enables vddio/vddpos/vddneg, then asserts reset for 200 ms and deasserts it for 200 ms; it sends two initialization command groups around DCS exit-sleep/display-on. This sequence is implemented, but its electrical/timing equivalence to the proven Beryllium downstream panel path has not been established.

Known device observation from the user's working 4.9 environment is 1080x2246 at 60 Hz with reported pixel clock 147160 kHz. The 6.18 driver currently uses 161331 kHz. This is a material unresolved mismatch, not proof by itself that the clock is wrong: the 4.9 and 6.18 porch totals and DSI PHY/PLL calculations must be compared before changing it. Do not silently substitute the 4.9 clock while retaining different porches.

Remaining display checks: compare the full downstream Tianma panel command sequence and DSI host/PHY programming with the 6.18 panel driver; verify actual compiled DTB panel node, reset polarity, regulator voltages/load, WLED backlight path, DPU topology, continuous-splash/framebuffer handoff, and DSI PLL/lane rate. No display fix or physical boot success is claimed by this audit.


## SynThinkV1-5.4 downstream KGSL source import — 2026-12-26

The correct boot-proven reference is `https://github.com/synarwars/SynThinkV1-5.4`. Its complete `drivers/gpu/msm/` directory (105 source/header/build files) is now imported into this Linux 6.18 repository at the same path. The matching public headers `include/linux/msm_kgsl.h` and `include/uapi/linux/msm_kgsl.h` are included. The obsolete `drivers/gpu/kgsl` gitlink to qualcomm-linux/kgsl is removed so there is one explicit downstream KGSL source tree.

The target GPU Kconfig sources `drivers/gpu/trace/Kconfig` and `drivers/gpu/msm/Kconfig`; the GPU Makefile descends into `msm/` for `CONFIG_QCOM_KGSL`. The imported Kconfig dependency was updated from legacy `QCOM_QFPROM` to `NVMEM_QCOM_QFPROM`; its unavailable `MSM_SUBSYSTEM_RESTART` select was removed. The production and experiment Beryllium config fragments no longer request `QCOM_KGSL_UPSTREAM` or `QCOM_KGSL_SORT_POOL`, which are not part of this downstream implementation.

This is the complete source import and initial integration, not yet a validated 6.18 API port. The 5.4 implementation has dependencies on legacy ION and older DMA-BUF, PM, devfreq, IOMMU/MMU, scheduler, and trace APIs. These must be ported/adapted and built before KGSL can safely be enabled in a flashable image. The known-booting 5.4 design uses KGSL for Android Adreno userspace alongside DRM MSM for DPU/DSI display; the 6.18 port must preserve that split and ensure DRM MSM does not claim the Adreno 630 device while KGSL owns it.

- [x] Import all 105 files from the correct `SynThinkV1-5.4/drivers/gpu/msm` directory.
- [x] Import matching public KGSL headers.
- [x] Remove the unrelated upstream KGSL gitlink and wire downstream Kconfig/Makefile.
- [x] Remove unsupported upstream-only config requests.
- [ ] Port legacy ION heap/memory interface to the 6.18 DMA-BUF framework and verify Android vendor ABI.
- [ ] Resolve all 6.18 compile/API failures in KGSL/Adreno/GMU/IOMMU/devfreq.
- [ ] Validate A630 GMU/SQE/ZAP firmware, clocks, regulators, OPPs, LLCC, interconnect, SMMU and DT bindings.
- [ ] Verify merged config and build all five DTBs plus the single flashable ZIP.
- [ ] Physical bootanimation and homescreen remain unverified; no boot success is claimed.


## Legacy ION dependency import for downstream KGSL — 2026-12-26

The SynThinkV1-5.4 KGSL source directly includes the legacy Linux ION interfaces and the vendor userspace UAPI. To avoid presenting a KGSL-only copy as a complete dependency port, the matching 5.4 `drivers/staging/android/ion/` core and MSM heap sources were also imported (26 files), together with `include/linux/ion.h`, `include/linux/msm_ion.h`, `include/uapi/linux/ion.h`, `include/uapi/linux/msm_ion.h`, and `include/uapi/linux/msm_ion_ids.h`. The staging Kconfig and Makefile now expose the legacy ION core and the production/experiment fragments select `STAGING`, `ION`, `ION_SYSTEM_HEAP`, and `ION_MSM_HEAPS`.

This intentionally restores the vendor ION ABI expected by the known-booting Android 13 userspace and KGSL source; it is not equivalent to merely enabling upstream DMA-BUF heaps. Linux 6.18 compatibility of this 5.4 ION implementation is not yet established. The ION and KGSL sources must be compile-tested together and audited for memory lifetime, DMA-BUF attachment, cache maintenance, secure heap, and SMMU behavior before release.


## SynThinkV1-5.4 downstream KGSL/ION port baseline — 2026-12-26

The correct reference repository is `synarwars/SynThinkV1-5.4`. Its `drivers/gpu/msm/` directory was imported into this 6.18 tree as 105 files (KGSL core, Adreno A3xx/A5xx/A6xx, A630 GMU/HFI, IOMMU/MMU, scheduler, power control, devfreq governors and related headers). The target keeps the imported source at `drivers/gpu/msm/`; there is no `drivers/gpu/kgsl` path or Qualcomm KGSL git submodule in `.gitmodules`.

The matching legacy ION implementation and public KGSL/ION headers are present under `drivers/staging/android/ion/`, `include/linux/` and `include/uapi/linux/`. Kconfig/Kbuild wiring selects `drivers/gpu/msm/Kconfig` and descends into `msm/`; the Beryllium production and experiment fragments select `CONFIG_QCOM_KGSL=y`, legacy ION, MSM heaps, A630 legacy SQE and the Qualcomm QFPROM dependency. The production installer keeps DRM MSM's display path while appending `msm.skip_gpu=1` so KGSL is the only Adreno owner.

The CI path now checks the in-tree downstream source and targets `out/drivers/gpu/msm/built-in.a`. The recovery ZIP workflow no longer pins or checks the removed `drivers/gpu/kgsl` submodule. This is a source import and build-integration attempt, **not yet proof that the 5.4 driver compiles cleanly against Linux 6.18 or probes on SDM845**. Remaining gates are compile/API fixes, link validation, A630 firmware/GMU/SQE/ZAP availability, KGSL device-node and Android GPU HAL ABI compatibility, display handoff, and physical bootanimation-to-HOME acceptance.


## Verified in-tree KGSL parity and CI blockers — 2026-12-26

The active 6.18 `drivers/gpu/msm/` subtree was compared against `synarwars/SynThinkV1-5.4` commit `e55932f48699ce2d5a264a1084482bc0841d58eb`: all 105 expected files are present; 104 blob hashes match exactly, and only `Kconfig` differs to carry the 6.18 NVMEM QFPROM dependency and A630 legacy-SQE option. The correct integration is in-tree `drivers/gpu/msm`; there is no Qualcomm KGSL submodule at `drivers/gpu/kgsl`. The existing `drivers/kernelsu` symlink points into the pinned `KernelSU` submodule.

CI investigation found two non-driver blockers:
- KGSL compile/link run #105 stopped in Kconfig because its checkout omitted submodules; `drivers/kernelsu/Kconfig` therefore resolved through a broken symlink. The KGSL workflow checkout now includes recursive submodules (commit `e5fd0c9b1d6e4342e555c267aebfda67f203ccea`).
- Recovery build #521 stopped at the boot-config gate because it still required nonexistent `CONFIG_QCOM_KGSL_UPSTREAM`. That stale requirement was removed (commit `3772c9f809a5c52bfe5327c436067a4cc065b0bb`). The preboot gate #420 passed; recovery build #522 passed its config stage and entered kernel/DTB compilation at the time of this note. KGSL compile/link run #106 is queued/in progress after the submodule fix.

This is still not physical boot proof. The current KGSL ownership design is: downstream KGSL binds Adreno 630; the installer sets the real built-in DRM MSM parameter `msm.skip_gpu=1`, while DRM MSM retains DPU/DSI display components. Runtime KGSL probe, vendor GPU HAL compatibility, DSI panel light-up, bootanimation and HOME remain unverified. The Tianma panel mode clock difference (6.18 161331 kHz vs the working 4.9 observation 147160 kHz) remains an explicit unresolved timing comparison; no speculative clock substitution has been made.


## Android display handoff compatibility — 2026-12-26

The Beryllium production and KGSL experiment fragments now explicitly enable `CONFIG_DRM_FBDEV_EMULATION=y` alongside the built-in `CONFIG_FB=y`, DPU, DSI, 10nm PHY, Tianma NT36672A panel and PMI8998 WLED. The hidden `DRM_MSM_KMS_FBDEV` Kconfig option is derived from DRM fbdev emulation when MSM KMS is selected. Boot-config and display-handoff validators now fail closed if the fbdev compatibility path is absent. This preserves a legacy framebuffer node for Android display stacks while retaining DRM/KMS for the upstream DPU/DSI path.


## Linux 6.18 KGSL compile re-audit — 2026-12-26 14:25 WIB

The first real 6.18 KGSL compile attempt exposed a hard failure that the earlier source-only checks missed:
- KGSL compile/link run #139, Actions run `51911516177`, failed while compiling `drivers/gpu/msm/kgsl.o`.
- The main five-DTB kernel build #555, Actions run `51911516189`, failed at the same KGSL compile point. Its source/config gate passed; kernel/DTB packaging did not run.
- The compiler reported the following Linux 6.18 API incompatibilities: missing `DEVFREQ_NAME_LEN`; missing `nth_page`; missing `dma_buf_get_flags()`; removed `dma_buf_attachment.dma_map_attrs`; removed `mm_struct.get_unmapped_area`; missing `set_dma_ops()`; missing Qualcomm `of_fdt_get_ddrtype()`; missing `place_marker()`; and the changed one-argument `class_create()` API.

The first compatibility patch is now committed on `main`:
- `eaaf551e7dd5f1329176b1c2109ee089ab1ad98b`: replace the removed devfreq name-length macro with a fixed 32-byte governor-name buffer.
- `cd8bc5c43184cfbc1ae0c178e5546aa61438e3f7`: use PFN-based page traversal; use the upstream global `get_unmapped_area()`; retain architecture-provided DMA ops rather than calling the removed setter; fall back to the base DDR property because the Qualcomm FDT DDR helper is absent upstream; remove the downstream-only marker; and use the 6.18 `class_create("kgsl")` signature.

Important: the two DMA-BUF incompatibilities remain unresolved and must not be papered over with unsafe no-op stubs:
- `dma_buf_get_flags()` controls cached/uncached handling and secure-buffer access checks. A replacement must preserve cache semantics and fail closed for secure buffers; blindly returning zero or skipping access validation can corrupt rendering or weaken secure memory.
- `dma_buf_attachment.dma_map_attrs` is no longer public. The replacement must preserve the intended I/O-coherency/cache synchronization semantics using the 6.18 DMA-BUF attachment API.

No new CI run is currently associated with the two API commits above; the previous failed run is evidence for the pre-patch revision only. The next validation must compile the updated `main` revision, resolve remaining DMA-BUF API failures and any subsequent errors, then link `vmlinux` and verify the built-in KGSL archive. The 5.4 source parity is established, but Linux 6.18 runtime compatibility is not.

- [x] Identify actual KGSL compile blockers from CI compiler output.
- [x] Apply the non-semantic Linux 6.18 API updates listed above.
- [ ] Port DMA-BUF flags/cache/secure-buffer semantics correctly.
- [ ] Remove remaining compile errors and complete KGSL compile/link.
- [ ] Re-run the full kernel + five-DTB build and verify the single ZIP artifact.
- [ ] Verify panel timing/power/handoff and bootanimation-to-HOME; physical boot remains unverified.


## Follow-up audit after API cleanup — 2026-12-26

Latest checked main revision: `80f8851e136b1666dee99e8149f752c7db04bedb`.

Additional downstream-only hooks found after the previous report and removed in three commits:
- `461f440520b399d988991dca6556eedcf95b9428`: removed the remaining KGSL core boot marker call.
- `710058eeb85e66c890f9b7cde7abb5bbb9bcb349`: removed the A6xx call to unavailable `of_fdt_get_ddrtype()`; retain the upstream per-core highest-bank-bit value rather than guessing DDR topology.
- `80f8851e136b1666dee99e8149f752c7db04bedb`: removed the GMU's unavailable `set_dma_ops()` call and two downstream-only marker calls.

The latest source re-scan confirms no remaining `set_dma_ops()`, `place_marker()`, `of_fdt_get_ddrtype()`, `nth_page()`, or `DEVFREQ_NAME_LEN` call in the scanned KGSL core/GMU/A6xx files. However, two critical Linux 6.18 DMA-BUF incompatibilities remain in `drivers/gpu/msm/kgsl.c`:
- `dma_buf_get_flags()` is still called when importing a buffer and when checking secure-buffer permissions.
- `dma_buf_attachment.dma_map_attrs` is still accessed to set `DMA_ATTR_SKIP_CPU_SYNC`.

These are semantic interfaces, not just compile syntax. The port is not complete until cached/uncached state, secure CP_PIXEL checks, and DMA cache synchronization are implemented using APIs actually available in this 6.18 tree. Do not replace these with zero flags or skip secure checks.

The latest commit `80f8851e...` has no GitHub Actions push workflow run associated with it at audit time. The prior #139/#555 failures predate these latest edits and do not validate them. No current successful KGSL compile, vmlinux link, five-DTB kernel package, or physical boot has been established.

Further audit boundaries:
- The imported KGSL subtree and ION core are present, but a complete audit of all 105 KGSL files, every ION heap backend, the final merged defconfig, firmware installation and Android vendor ABI has not passed.
- The DRM MSM/DPU/DSI panel path remains separate from KGSL. The Tianma panel clock/power/DSI handoff risk described above is still open.
- No boot-to-bootanimation/HOME result exists.

- [x] Remove the additional obvious downstream-only hooks listed above.
- [ ] Port DMA-BUF cached flags, secure-buffer authorization and CPU sync semantics.
- [ ] Rebuild KGSL after these edits; the current commit has no associated CI run.
- [ ] Audit all ION heaps and the final merged production config.
- [ ] Complete full kernel/DTB/ZIP CI and inspect logs/artifact.
- [ ] Validate bootanimation and HOME on hardware; not proven.


## Whole-subsystem re-audit and compatibility follow-up — 2026-12-26 15:59 WIB

Scope reviewed beyond KGSL: GPU ownership, ION/DMA-BUF, DRM MSM/DPU/DSI, Tianma panel, NVT touch, Beryllium DTB list, Android first-stage config, boot/AVB handling, AnyKernel3 packaging and CI trigger coverage.

### Confirmed defects and source corrections

- [x] The previous KGSL/ZIP compile failure was reproduced from Actions run `51919878421` / `51919878482` at commit `80f8851e136b1666dee99e8149f752c7db04bedb`. Exact compiler blockers: `dma_buf_get_flags` is absent from upstream 6.18, and `struct dma_buf_attachment` has no `dma_map_attrs` member.
- [x] Restore the legacy Android importer DMA-map attribute field in the local `include/linux/dma-buf.h` attachment structure. The existing ION exporter and KGSL importer both use this field to preserve `DMA_ATTR_SKIP_CPU_SYNC` semantics.
- [x] Add `ion_get_flags()` to the ION kernel API and implementation. It returns allocation flags only for DMA-BUFs exported by this ION instance.
- [x] Update KGSL cache-mode detection to use `ion_get_flags()`; unknown/non-ION exporters are treated as uncached.
- [x] Fix a security fail-open in KGSL secure DMA-BUF import: CP_PIXEL authorization is now checked before attachment/mapping, and an unknown exporter or unreadable flags rejects the secure import instead of skipping the access check.
- [x] Remove the second duplicate set of five Tianma Beryllium DTB entries from `arch/arm64/boot/dts/qcom/Makefile`. The five NVT/Tianma variants remain listed once; the EBBG variants remain separate.
- [x] Expand the production ZIP workflow path filter to rebuild on kernel/driver/header/config/build-system source changes, including DMA-BUF core changes.
- [x] Pin the KGSL link-check checkout to `${{ github.sha }}` instead of a moving `main` ref so the tested source is the exact triggering commit.

### Current source-level subsystem status

- GPU/KGSL: downstream source exists under `drivers/gpu/msm/` and is connected through `drivers/gpu/Kconfig` and `drivers/gpu/Makefile`. The old `drivers/gpu/kgsl/` path is absent by design; it is not the implementation path. The ION/KGSL compatibility edits above are awaiting a fresh full compile/link result.
- GPU ownership: the installer’s `msm.skip_gpu=1` parameter is real. `drivers/gpu/drm/msm/adreno/adreno_device.c` defines the parameter and gates Adreno match detection/registration. This is source-level ownership separation only; it does not prove KGSL probe, A630 firmware, GMU boot, or Android GPU HAL operation.
- ION/DMA-BUF: ION is built-in and required by KGSL. The local DMA-BUF attribute extension and ION flag accessor now preserve the relevant downstream semantics. The fresh build must still validate the ION heaps and every KGSL object after these changes.
- DRM/display: the production configuration selects DRM MSM, DPU, DSI, 10nm PHY, NT36672A panel, WLED and SPMI regulators. The source handoff checker covers the DPU splash/scanout and DSI clock/PHY topology, but this is not a live display test.
- Tianma panel: the unresolved mode clock remains a release blocker. Stock device evidence reports 147160 while the current DRM mode declares 161331. The checker still reports this mismatch for review. No blind clock substitution has been made; refresh, porch totals, lane rate, byte clock and PLL must be reconciled together.
- Touch: the built-in Beryllium NT36xxx driver is selected for the NVT/Tianma artifact and the generic NVT driver is disabled. DTS names the Novatek firmware variants, but runtime firmware availability, I2C probe, IRQ and touch input remain unverified.
- DTBs: five NVT/Tianma and five EBBG board revisions are represented in source. Board-ID/MSM-ID validators are static/compiled-DTB gates; they do not prove which FDT the bootloader selects on the actual device.
- Android first stage: config fragment/checker covers UFS, device mapper/verity, ext4/F2FS/fscrypt, Binder, devtmpfs, SELinux, SPMI, SMMU and USB gadget. Actual mount/first-stage behavior on the user's SYSTEM_EXT ROM and on dynamic-partition ROMs is still unverified.
- Boot/recovery: the production artifact remains one AnyKernel3 ZIP with one root `Image.gz-dtb` containing five appended FDTs, no loose DTBs/folder, and no restore/rollback utility. Installer targets the A-only `boot` partition. Stock boot/vbmeta preservation and the actual post-flash boot image have not been verified without the corresponding device images.
- BakaSU: the last KGSL build log reports `__flush_dcache_area not found` during its compatibility-symbol scan while finding the other listed symbols. It did not stop the build at that point, but the manual-hook/cache-flush compatibility still needs a focused review before calling BakaSU fully validated.

### Latest CI state at time of this entry

- Previous source revision `80f8851...`: KGSL compile/link and recovery ZIP build failed at the two DMA-BUF API errors above.
- New source commits: `e3f3cab` (DMA-BUF attachment attribute), `d4c1e74` (ION flags API), `29df74c` (ION implementation), `80fc1b9` (KGSL use + fail-closed secure check), `4d4f91d` (DTB list cleanup), `ab92c01` (DMA-BUF trigger coverage), `837c0b3` (broad source rebuild trigger), `7598b35` (exact SHA KGSL checkout), `692476a` (recovery workflow self-trigger).
- Fresh runs are queued/in progress: recovery ZIP run `51925499812`, five-DTB compile audit `51925499918`, and KGSL link check `51925476510`. These are not passes yet; their final results must be checked before producing a flashable artifact.

### Release gate

Do not label the kernel boot-fixed, do not claim bootanimation/HOME, and do not recommend flashing until the fresh full kernel + five-DTB build, KGSL archive/link checks, ZIP acceptance audit, boot-image/AVB checks and a real Beryllium boot-to-HOME test have passed. The panel-clock mismatch and BakaSU compatibility-symbol question remain open.


## First-stage UFS PHY cross-check — 2026-12-26

The user's previously supplied `/vendor/etc/fstab.qcom` evidence shows separate first-stage ext4 mounts for `system`, `cust` → `/system_ext`, and `vendor`; the `super` partition is absent on the current ROM. That fstab contains no AVB, dm-verity, fscrypt, inlinecrypt or dynamic-partition flags. Therefore the current SYSTEM_EXT ROM's first-stage storage requirement is the built-in UFS host + Qualcomm UFS glue + UFS PHY + ext4, not a guessed super/verity stack. The existing extra dm-verity/fscrypt options are not harmful but are not proven requirements for this ROM.

A second source cross-check found that `drivers/phy/qualcomm/Kconfig` defines `PHY_QCOM_QMP_UFS` separately from `PHY_QCOM_QMP_USB`; it defaults to the parent QMP option but was not explicitly required by the boot-config checker. Corrective change: explicitly set `CONFIG_PHY_QCOM_QMP_UFS=y`, require it in `check_beryllium_boot_config.py`, and gate the recovery ZIP build on it. This ensures the SDM845 UFS PHY driver is not left implicit. The current fstab and source config still do not establish a physical UFS boot.


## Source inventory parity against the boot-proven SynThinkV1-5.4 — 2026-12-26

Compared the exact repository paths in `synarwars/SynThink-6.18` main against `synarwars/SynThinkV1-5.4` main:

- `drivers/gpu/msm/`: 105/105 file names present in 6.18; no missing or extra file names. 93 blobs are byte-identical; 12 files have 6.18 changes (Kconfig, Adreno core/3xx/5xx/6xx/GMU, KGSL core/device/GMU/IOMMU/pwrscale/snapshot).
- `drivers/staging/android/ion/`: 8/8 root files present; 5 byte-identical and 3 changed.
- `drivers/staging/android/ion/heaps/`: 18/18 file names present; 17 byte-identical and the Qualcomm `msm_ion_dma_buf.c` has a 6.18 change.
- Qualcomm KGSL/ION kernel and UAPI headers are present. `msm_ion.h`, `msm_kgsl.h`, and all four ION/KGSL UAPI headers are byte-identical to the 5.4 reference. `include/linux/ion.h` has the additional 6.18 `ion_get_flags()` API added in this audit.

Conclusion: the KGSL and ION source-file inventory is fully ported from the selected SynThinkV1-5.4 reference at the path/file level. This does not mean the port is compile-complete or runtime-compatible: the changed 6.18 files still require a clean compile/link, firmware validation, KGSL probe and GPU HAL runtime test.


BakaSU cache-flush symbol clarification: the `__flush_dcache_area not found` compatibility-scan line is not itself a blocker on Linux 6.18. At the pinned BakaSU commit, `kernel/hook/arm64/patch_memory.c` selects `dcache_clean_inval_poc(start, end)` for kernels >= 5.14; Linux 6.18 declares that routine in `arch/arm64/include/asm/cacheflush.h`. The legacy `__flush_dcache_area` branch is not selected. Keep the source-level/manual-hook build check, but do not treat that one absent legacy symbol as a missing 6.18 dependency.


## Latest gate results after the whole-tree changes

- PASS — five NVT/Tianma DTB compile audit, run `51925690597`, candidate source commit `e46e6d62ff6c6f5640a5517dc519787b16f96b4f`.
- PASS — preboot source/config readiness gate, run `51925685271`, commit `e8d434b50c9ea8138c666623147dda559ce7c2c9`; this includes the explicit UFS QMP PHY requirement.
- PASS — known-good SynThink 5.4 cross-reference, run `51925680323`, commit `79c58972901db743775d46c41fcb560e90cd7196`.
- PENDING — production one-ZIP kernel + five-DTB build, run `51925690605`, commit `e46e6d62ff6c6f5640a5517dc519787b16f96b4f`.
- PENDING — KGSL SDM845 compile/link check, run `51925680322`, commit `79c58972901db743775d46c41fcb560e90cd7196`.
- The artifact-acceptance workflow is skipped until the production ZIP workflow completes and uploads an artifact. No current flashable artifact has been validated.


## Actual failure follow-up — KGSL bus then timer API — 2026-12-27 01:30 WIB

The previous commit `47262b1294225fd02b3cf5fd7b5b803285979ac5` did not pass:
- Recovery ZIP build `51931081188`: FAILED.
- KGSL compile/link `51931081234`: FAILED.
- Preboot source readiness `51931081193`: PASS only for static source/config checks.

The log shows that the KGSL bus API errors were passed far enough for the build to compile `kgsl_drawobj.c`, where it then failed because that translation unit did not include `<linux/timer.h>`. Missing declarations were `from_timer()`, `del_timer()`, and `del_timer_sync()`; this is a missing direct include, not a reason to disable timers or change drawobj behavior.

Corrective commit: `23ea7962d7fa545324011a896429d1dea413e800` adds `#include <linux/timer.h>` to `drivers/gpu/msm/kgsl_drawobj.c`.

New CI runs on this exact commit:
- Recovery ZIP: `51990284211` — queued at time of audit.
- Preboot readiness: `51990284201` — queued at time of audit.
- KGSL compile/link: `51990284134` — queued at time of audit.

Do not call the timer fix validated until these exact-SHA runs complete. The prior two runs failed and no flashable ZIP was produced.


## CI failure correction — 2026-12-27

Latest main at inspection: `fbd8c6d5b386a689e1ca40aec572e580af8eef00`.

The newest CI evidence exposed two concrete source failures, not vague warning noise:

- Preboot source gate and both NVT/FTS package jobs stopped in `check_beryllium_board_revisions.py`: the checker requires `qcom,rpmh-regulator.h`, but `include/dt-bindings/power/qcom-rpmpd.h` did not include it. Added the missing binding include so RPMh regulator level constants used by the Beryllium KGSL DT are declared.
- KGSL compile/link run `52014587454` failed at `drivers/gpu/msm/kgsl_pwrscale.c:839`: Linux 6.18 no longer exposes the legacy `hrtimer_init()` API; the header provides `hrtimer_setup()`. Replaced the legacy init + callback assignment with the current four-argument `hrtimer_setup()` call.

Commits are intentionally small and isolated. The next CI run must prove both fixes; do not mark either fixed until the source gate, NVT package, FTS package, and KGSL compile/link jobs complete successfully. Later KGSL compiler/linker errors may still surface after this first blocker is removed.

The latest boot/AVB static audit passed, but its scope is only image-format/source validation. No candidate Arrow boot image or captured runtime evidence is present in the repository. Physical POCO splash → completed bootanimation → HOME, display/backlight, touchscreen, KGSL firmware/GMU/ZAP and Android GPU HAL remain unverified. No flash approval is granted by these source fixes.


## Follow-up CI audit — 2026-12-27

Latest confirmed failures from the completed attempt at `32356cae`:

- KGSL `kgsl_sharedmem.c`: missing declarations for `vmap`, `vunmap`, `VM_IOREMAP`, `of_property_read_u32_array`; removed `strlcpy`.
- FTS imported Action #203 source: removed downstream `of_get_named_gpio_flags`; Linux 6.18 framebuffer headers no longer export the legacy `FB_EVENT_BLANK` token.

Changes committed:
- `3742b1ba`: explicit Linux OF/vmalloc includes and `strscpy` migration in KGSL shared memory.
- `f7750b45`: compatibility definition for the established FB blank event number.
- `2332ecc3`, `5255f184`, `9dc62ff4`, `46d51eab`: FTS OF-GPIO compatibility helper, generator corrections and placement fixes.
- `897619ad`: regression check requiring the Linux 6.18 OF-GPIO port and rejecting the removed helper call.

Validation boundary:
- Preboot source gate passed on `3742b1ba`; this does not prove kernel compilation or boot.
- FTS import, source tests and config stage passed on `3742b1ba`; its kernel+DTB compile was still running when inspected. That revision predates the final OF-GPIO generator corrections.
- KGSL compile/link job on `3742b1ba` passed source/configuration setup and was still in its build/configure stage when inspected.
- Latest commit `897619ad` has new preboot, NVT and FTS workflow runs queued. Do not treat cancelled intermediate runs as passes.
- No completed candidate ZIP, no physical device boot, and no bootanimation-to-HOME runtime evidence are confirmed yet. Display/DRM-to-panel handoff, FTS notifier semantics on a DRM-only Android display, KGSL firmware/GMU/ZAP, and actual bootloader DTB selection remain open acceptance items.


## CI failure audit — 2026-12-27 (latest failed build)

Runs `52025318082` (NVT) and `52025318041` (FTS), commit `897619ad`, both failed before kernel compilation. The exact importer error was:

`FTS core still calls removed of_get_named_gpio_flags API`

Root cause: the imported FTS source was already rewritten to call a compatibility helper, but the helper's own symbol name contained the legacy substring `of_get_named_gpio_flags(`. The importer's residual-API guard therefore rejected its own compatibility helper. Fixed by renaming it to `synthink_of_get_named_gpio_with_flags` and aligning the FTS source regression checker (`7100a18d`, `fe47f507`).

A separate KGSL compile/link run at `3742b1ba` exposed more Linux 6.18 API issues in `kgsl_snapshot.c`: missing vmalloc/kstrtox/panic notifier/string declarations, old `strlcpy`/`strtobool`, and a mutable `bin_attribute *` callback parameter. Fixed with explicit headers, `strscpy`, `kstrtobool`, and the const bin-attribute callback signature in `9245db2f`. This is a source-level correction only; KGSL must be rebuilt before it is considered validated.

Do not treat intermediate runs on `7100a18d` or `fe47f507` as final acceptance. New NVT/FTS/preboot runs are triggered by `fe47f507`; the KGSL change at `9245db2f` also needs its dedicated compile/link workflow to finish. No ZIP or device boot is certified by this report.


## Latest follow-up — 2026-12-27 06:58 WIB

Further inspection of the FTS importer failure showed the actual source spelling was not guaranteed to be the exact token `of_get_named_gpio_flags(`: the original guard only entered the compatibility block for that exact spelling, while the residual guard accepted whitespace before the opening parenthesis. This made the importer reject the source without applying the helper rewrite. The importer now detects the legacy call with a whitespace-tolerant regular expression and rewrites all matching call sites (`7a967808`). The earlier helper-name-only fix was insufficient and must not be described as the final fix.

The dedicated KGSL workflow also did not watch the FTS importer path even though its job invokes that importer. Added the missing path trigger in `.github/workflows/kgsl-sdm845-link-check.yml` (`d1ef8ac6`), so changes to the importer re-run the KGSL integration check.

Latest exact source fixes already committed:
- `9245db2f`: Linux 6.18 API port in `kgsl_snapshot.c` (headers, `strscpy`, `kstrtobool`, const `bin_attribute` callback).
- `7a967808`: whitespace-tolerant FTS GPIO API detection/rewrite.
- `d1ef8ac6`: KGSL workflow watches the importer it actually executes.

Validation state at this update:
- Latest workflow set on `d1ef8ac6`: KGSL compile/link in progress; NVT and FTS ZIP workflows queued.
- Previous FTS attempts on `897619ad` and `7100a18d` failed at the importer pre-build gate; they are not compile results.
- Previous KGSL attempt on `9245db2f` also failed at the same importer step, so the `kgsl_snapshot.c` fixes have not yet been compile-validated.
- No recovery ZIP is certified, and no physical boot-to-bootanimation-to-HOME evidence is present. Flash approval remains false.
