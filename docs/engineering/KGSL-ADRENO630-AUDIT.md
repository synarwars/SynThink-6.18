# Adreno 630 / KGSL compatibility audit — POCO F1

Audit date: 2026-12-23
Target: Xiaomi POCO F1 (beryllium), SDM845, Android 13
Status: **Qualcomm KGSL source is integrated and compile/link verified; runtime firmware and Android vendor userspace compatibility remain open blockers.**

## Device evidence supplied by the user

Captured from the currently working Linux 4.9.337-Chimera-V4 ROM/kernel:

- KGSL GPU model: `Adreno630v2`.
- KGSL power-level count: `8`; max level index `0`, min level index `7`.
- KGSL device node identity: `234:0` (the device node is `/dev/kgsl-3d0`).
- Current sampled GPU clock: `257 MHz`.
- Vendor firmware files present:
  - `/vendor/firmware/a630_gmu.bin`
  - `/vendor/firmware/a630_sqe.fw`
  - `/vendor/firmware/a630_zap.mdt`, `a630_zap.elf`, `a630_zap.b00`, `a630_zap.b01`, `a630_zap.b02`
- The user's search under `/vendor/lib/modules` returned no KGSL/GPU/Adreno module names. This suggests the running ROM driver may be built-in, but the command alone does not prove the complete module layout.
- Earlier device evidence also showed `/sys/class/kgsl/kgsl-3d0`, a bound `kgsl-3d` platform device, `msm-adreno-tz` devfreq governor, and KGSL sysfs ABI files.

## Source-tree audit

- [x] The current Linux 6.18 tree contains upstream `drivers/gpu/drm/msm/adreno/` including A6xx GPU and GMU support, with A630-specific code paths.
- [x] The device config enables `CONFIG_DRM_MSM=y`, `CONFIG_QCOM_LLCC=y`, and `CONFIG_QCOM_OCMEM=y`.
- [x] No `drivers/gpu/msm/` Qualcomm KGSL driver tree or KGSL Kconfig symbol was found in the recursive source-tree inventory.
- [x] The device config explicitly documents that mainline DRM MSM is not a drop-in replacement for the downstream KGSL character-device ABI.
- [x] Qualcomm KGSL submodule is integrated and compiles/links built-in for SDM845/A630 (CI #16: 84 KGSL archive members; 570/569 KGSL symbols in unstripped/linked vmlinux).
- [ ] No proof yet that this Android 13 ROM's gralloc/HWC/GL stack can operate on the upstream DRM MSM render-node/DRM interfaces instead of KGSL.
- [ ] No 6.18 GPU runtime test has occurred.

## Firmware and Device Tree cautions

The device vendor partition contains split Qualcomm A630 firmware artifacts (`a630_gmu.bin`, `a630_sqe.fw`, and ZAP MDT/ELF/Bxx files). The upstream DRM MSM firmware lookup and DT bindings must be audited against the exact vendor filenames and firmware packaging before boot testing. Do not rename or copy firmware speculatively.

The Beryllium common DTS currently has an A630 ZAP firmware declaration in its remoteproc/firmware area. That declaration must not be assumed to satisfy the DRM MSM A6xx GMU/SQE firmware requests. Inspect the complete GPU/GMU node, OPP table, clocks, power domains, interconnects, IOMMU and firmware names before changing DTS.

## Engineering decision / next steps

1. Keep KGSL/HAL compatibility explicitly **not complete** even though the driver source now compiles and links.
2. Identify the exact vendor Android GPU userspace expectations (KGSL ioctl/sysfs and HWC/gralloc implementation) from the ROM's vendor configuration and libraries; do not infer compatibility from the GPU model alone.
3. Evaluate a maintained SDM845 KGSL source port against Linux 6.18 APIs and this device's downstream KGSL ABI. A source drop is not accepted until it builds and its ABI is checked.
4. Separately audit upstream DRM MSM A630 DT/firmware support as a possible alternative only if the ROM userspace stack is demonstrably DRM-compatible.
5. Do not claim Android boot-to-home readiness, create a flashable package, or ask the user to flash a GPU-incomplete build.
6. Preserve the known-good 4.9.337-Chimera-V4 boot path.

## Current CI note

CI #131 (run `51226458670`) was cancelled during ARM64 configuration/preparation. It did not publish a build artifact and provides no validation of the current source/configuration.


## Official Qualcomm KGSL source candidate (2026-12-23)

Repository inspected: https://github.com/qualcomm-linux/kgsl
Branch: `gfx-kernel.le.0.0`
Exact branch commit inspected: `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473`

- [x] Qualcomm's maintained KGSL source contains `QCOM_KGSL` Kconfig and the `msm_kgsl` driver build, including the A6xx GPU/GMU implementation.
- [x] `adreno-gpulist.h` contains an explicit `adreno_gpu_core_a630v2` definition. It requests firmware names `a630_sqe.fw`, `a630_gmu.bin`, and `a630_zap.mdt`, matching the three corresponding firmware files observed in the user's vendor partition.
- [x] The source contains kernel-version conditionals covering Linux 6.17/6.18-era API changes (including a 6.19 boundary in the mmap helper), making this a materially better port candidate than an old 4.9-only KGSL tree.
- [x] The source's `config/gki_k2c.conf` enables `QCOM_KGSL_UPSTREAM`; its Kconfig describes this option as stubbing downstream dependencies for upstream-kernel compilation.
- [ ] This source is not yet integrated into SynThink. Its Kbuild/Kconfig wiring, upstream stub completeness, SDM845 QFPROM/NVMEM dependencies, devfreq governor, firmware search paths, and Android KGSL ioctl/sysfs ABI still require a clean compile and review.
- [ ] The Qualcomm branch's build documentation describes integration through the Qualcomm `meta-qcom` build recipe. Direct integration into this upstream stable kernel has not yet been proven.

### Port decision

Treat commit `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473` as the pinned source candidate for a controlled port experiment, not as an already compatible driver. Do not merge it into the device kernel config or claim KGSL support until the integration compiles, the SDM845 DT node binds, and the required Android userspace ABI is checked. Keep the existing upstream DRM MSM path separate; do not enable both drivers on the same GPU node without an explicit resource/ownership design.


## Device diagnostic update — 2026-12-23 (user-provided)

Latest command output from the currently running 4.9.337-Chimera-V4 Android 13 environment:

- [x] GPU model: `Adreno630v2`.
- [x] Power-level count: `8`; max index `0`; min index `7`.
- [x] KGSL character device identity: `234:0` (`/dev/kgsl-3d0`).
- [x] Sampled `clock_mhz`: `257` MHz. This is an instantaneous sample, not a maximum-frequency declaration.
- [x] Vendor firmware inventory: `a630_gmu.bin`, `a630_sqe.fw`, `a630_zap.mdt`, `a630_zap.elf`, and `a630_zap.b00/.b01/.b02` under `/vendor/firmware`.
- [x] No KGSL/GPU/Adreno-named entries were returned by the specific `/vendor/lib/modules` listing. This does not rule out modules in another vendor module directory; prior evidence already shows a bound KGSL platform driver.

## Pinned Qualcomm source review — follow-up

Reviewed the exact source candidate at commit `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473` in `qualcomm-linux/kgsl`:

- [x] `Kconfig` defines `QCOM_KGSL`; it depends on `ARCH_QCOM` and either `NVMEM_QCOM_QFPROM` or `QCOM_QFPROM`, and selects `QCOM_MDT_LOADER`, `INTERVAL_TREE`, and `TRACE_GPU_MEM`.
- [x] `adreno-gpulist.h` defines the A630v2 core and names the three matching firmware payloads `a630_sqe.fw`, `a630_gmu.bin`, and `a630_zap.mdt`.
- [x] The source includes the KGSL UAPI header `include/uapi/linux/msm_kgsl.h` and its in-tree Kbuild object list includes the A6xx/GMU implementation.
- [ ] This repository is structured as a Qualcomm external-module source drop: its top-level `Makefile` expects `KERNEL_SRC`, and its `Kbuild` includes Qualcomm-specific config and downstream dependency shims. It cannot safely be added by merely setting `CONFIG_QCOM_KGSL=y`.
- [ ] The exact in-tree integration needs a deliberate Kbuild adaptation, dependency/header audit, QFPROM/NVMEM selection, devfreq governor decision, and a clean 6.18 compile. No source files have been copied or wired into the kernel yet.

## Device-tree / firmware finding

- [x] Upstream `sdm845.dtsi` has a shared `gpu@5000000` node compatible with `qcom,adreno-630.2`, with GPU registers, GMU, Adreno SMMU, OPP table, and graphics memory interconnect.
- [x] Beryllium common DTS sets `&gpu { status = "okay"; }` and has a ZAP-shader firmware declaration at `qcom/sdm845/beryllium/a630_zap.mbn`.
- [ ] That DTS firmware path/suffix is not the same string as the user's observed vendor firmware path/name `/vendor/firmware/a630_zap.mdt`. Verify firmware search paths and the separate ZAP remoteproc-vs-KGSL GMU requests before changing it; do not rename or copy files speculatively.
- [ ] GPU node ownership must be resolved before enabling KGSL: do not bind KGSL and DRM MSM to the same hardware node simultaneously without an explicit ownership design.

## Updated gate

KGSL source candidate identified and A630v2 firmware naming cross-checked, but KGSL integration, compile, DT binding, Android ioctl/sysfs ABI, GPU/HAL operation, and device boot-to-home are all still **pending**. CI #131 (run `51226458670`) was cancelled during configuration/preparation and published no artifact.


## Latest device diagnostic and CI #132 confirmation (2026-12-23)

Additional user-supplied shell output confirms:

- `gpu_model=Adreno630v2`.
- `num_pwrlevels=8`, `max_pwrlevel=0`, `min_pwrlevel=7`.
- KGSL device identity `234:0`; sampled `clock_mhz=257`.
- Firmware files present: `a630_gmu.bin`, `a630_sqe.fw`, `a630_zap.mdt`, `a630_zap.elf`, `a630_zap.b00`, `a630_zap.b01`, `a630_zap.b02`.
- The search of `/vendor/lib/modules` returned no matching KGSL/GPU/Adreno module name. This is only a filename inventory; it does not prove whether the active 4.9 driver is built-in or supplied elsewhere.

CI #132 (run `51229497789`, commit `7731682cd1506b98d0603a9395271f8ce1a84190`) passed a full LLVM 23.1.8 ARM64 `Image.gz` + EBBG/Tianma DTB build and compiled-DTB validation. Artifact `17621493087` was downloaded and inspected; its .config contains Android Binder/BinderFS, dm-verity, ext4/fscrypt, SELinux, DRM MSM and BakaSU Manual Hook as built-in. It does not contain `CONFIG_QCOM_KGSL`, and no KGSL source is present in SynThink-6.18. Therefore CI #132 is a successful kernel/DTB compilation, **not** GPU/HAL compatibility proof, a flashable boot package, or a device boot test.

- [ ] Continue controlled port evaluation of Qualcomm KGSL commit `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473`; no source has yet been imported into SynThink-6.18.
- [ ] Confirm the candidate's A630v2 registration and firmware loading against the exact SDM845 DTS resources, not only matching filenames.
- [ ] Build-test the complete candidate and its upstream stubs/dependencies before enabling it in the Beryllium config.
- [ ] Verify the exact ROM's KGSL ioctl/sysfs ABI and HWC/gralloc userspace before deciding whether KGSL or DRM MSM should own the GPU.
- [ ] Boot-image packaging and physical tests remain blocked until the above compatibility and boot-chain checks are complete.

## Pinned Qualcomm source candidate — integration feasibility review (2026-12-23)

Candidate: `qualcomm-linux/kgsl`, branch `gfx-kernel.le.0.0`, commit `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473`.

- [x] Inspected the candidate tree: 264 tracked paths, including 184 C/header source files; it contains the KGSL core, Adreno A6xx/GMU code, ioctl, IOMMU, power-control, sysfs, devfreq and trace components.
- [x] Candidate `Kconfig` defines `QCOM_KGSL`, depending on `ARCH_QCOM` and QFPROM NVMEM support, and selects `QCOM_MDT_LOADER`, `INTERVAL_TREE` and `TRACE_GPU_MEM`.
- [x] Candidate `Kbuild` links the driver as `msm_kgsl.o` and includes its A6xx/GMU implementation, optional compat support, KGSL sysfs and the `msm-adreno-tz` governor source when the matching upstream governor is unavailable.
- [x] Candidate `config/gki_k2c.conf` enables the `QCOM_KGSL_UPSTREAM` compatibility define and chooses `simple_ondemand` unless `QCOM_SCM_ADDON` is enabled. This default differs from the user's current ROM governor (`msm-adreno-tz`) and must be an explicit device decision, not silently inherited.
- [x] The source's A630v2 firmware names align with the observed vendor filenames `a630_sqe.fw`, `a630_gmu.bin` and `a630_zap.mdt`.
- [ ] The candidate is distributed as a Qualcomm graphics driver project and its documented build path is via the `meta-qcom` recipe. Direct in-tree Kconfig/Kbuild integration into upstream stable v6.18 has not been tested.
- [ ] The `QCOM_KGSL_UPSTREAM` stubs, `downstream_dependencies` headers, SDM845 QFPROM support, interconnect/LLCC/IOMMU interfaces and 6.18 API conditionals must be reviewed and compiled in a controlled branch before merging.
- [ ] Reconcile the upstream Beryllium DTS ZAP declaration (`qcom/sdm845/beryllium/a630_zap.mbn`) with the KGSL candidate's `a630_zap.mdt` firmware request and the actual vendor filesystem packaging. Do not rename or copy firmware based on filename similarity alone.
- [ ] Keep `DRM_MSM` and KGSL GPU-node ownership mutually exclusive until an explicit resource-binding design proves coexistence is safe. The current working ROM exposing both `/dev/dri/card0` and `/dev/kgsl-3d0` does not prove two new drivers can bind the same DT GPU node.

## Latest upstream-kernel CI evidence (2026-12-23)

- [x] CI #132 (run `51229497789`, commit `7731682cd1506b98d0603a9395271f8ce1a84190`) completed successfully. LLVM 23.1.8 compiled and linked `vmlinux`, produced `Image.gz`, built both EBBG/Tianma DTBs, passed the compiled-DTB panel/touch validators and uploaded artifact `17621493087` (SHA-256 `ec8dd84e1b18559d3c142e263b23e55a158243cb9185a3e238936388fedc207b`).
- [x] CI #132 validates the current non-KGSL upstream DRM MSM baseline only; the artifact contains Image.gz, two DTBs, `.config`, `System.map` and manifest. It is not a boot image or recovery ZIP and does not validate GPU/HAL or physical boot.
- [ ] Add KGSL only in an isolated port branch, then require a separate full build and inspect final `.config`, symbol/link map, DTB binding and firmware requests before considering a merge.


## Qualcomm KGSL candidate — deeper Kconfig, DTS and ABI review (2026-12-23)

Pinned candidate reviewed at `qualcomm-linux/kgsl` commit `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473`:

- [x] Candidate `adreno-gpulist.h` has `adreno_gpu_core_a630v2` (GPU revision A630, core 6.3.0) and exact firmware requests `a630_sqe.fw`, `a630_gmu.bin`, `a630_zap.mdt`. These three names match files in the user's vendor firmware directory.
- [x] Candidate Kconfig defines `QCOM_KGSL`, depending on `ARCH_QCOM` and `NVMEM_QCOM_QFPROM || QCOM_QFPROM`; Linux 6.18 source provides `NVMEM_QCOM_QFPROM`. The candidate also exposes `QCOM_KGSL_UPSTREAM` to stub downstream dependencies.
- [x] Candidate source includes KGSL power-control sysfs implementations for `gpu_available_frequencies`, `gpuclk`, `gpubusy`, `max_pwrlevel`, `min_pwrlevel`, and `num_pwrlevels`, plus `gpu_model` in the Adreno sysfs code. This is promising ABI overlap, but the full sysfs/ioctl contract still needs comparison against the actual ROM vendor blobs.
- [x] Linux 6.18 `sdm845.dtsi` GPU node has `compatible = "qcom,adreno-630.2", "qcom,adreno"`, the GPU register resources, Adreno SMMU, OPP table and `qcom,gmu` link; the common Beryllium DTS enables `&gpu`. This is a plausible binding path for the candidate's `qcom,adreno` probe check, not a successful binding test.
- [!] **Frequency-table mismatch:** upstream SDM845 GPU OPPs currently list 710/675/596/520/414/342/257 MHz, while the running ROM reported 844/710/596/520/414/342/257/144 MHz. The 844 MHz top and 144 MHz bottom are absent from the current upstream DTS OPP table. Do not copy ROM frequencies blindly; reconcile voltage/OPP/bandwidth data and the exact A630 silicon limits first.
- [!] **Governor mismatch:** candidate `config/gki_k2c.conf` selects `simple_ondemand` unless `CONFIG_QCOM_SCM_ADDON=y`; the current ROM reports `msm-adreno-tz`. Candidate Kbuild can compile its own MSM Adreno-TZ governor when selected, but default build behavior does not match the ROM. Decide and validate this deliberately rather than assuming governor parity.
- [!] Candidate repository README documents integration via Qualcomm `meta-qcom` recipe. Its Kbuild is written as a standalone external-module build and includes a broad downstream-dependency stub directory. It is not a ready-made in-tree Linux-stable patch. Direct in-tree wiring, include paths, stubs, and all Linux 6.18 API adaptations need an isolated build experiment.
- [ ] Import no candidate files into the production Beryllium build until the above dependencies and Kbuild integration are resolved. No KGSL source is currently in SynThink-6.18.
- [ ] Validate candidate against SDM845 GPU/GMU clocks, regulators, power domains, interconnect/bandwidth, IOMMU/SMMU, reserved memory and ZAP firmware-loader path. Existing `zap-shader` declaration points to `qcom/sdm845/beryllium/a630_zap.mbn`, whereas the vendor inventory contains split MDT/ELF/Bxx files; do not assume these are interchangeable.
- [ ] Keep DRM MSM and KGSL ownership mutually exclusive for the same GPU node unless a reviewed design proves otherwise.

**Decision:** the Qualcomm candidate is materially relevant and contains the correct A630v2 firmware/core identity and much of the KGSL ABI surface, but it is **not yet port-ready or build-validated** for this kernel. The OPP table, governor defaults, DTS/firmware contract and Kbuild integration are now explicit blockers to resolve before adding it to the device config.

## Isolated source import checkpoint (2026-12-23)

- [x] The source candidate is now pinned in the separate SynThink branch `kgsl-port-experiment` as submodule `drivers/gpu/kgsl`, exact gitlink `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473`.
- [x] `.gitmodules` points to `https://github.com/qualcomm-linux/kgsl.git`; recursive checkout is already enabled in the existing LLVM workflow.
- [x] Main branch is intentionally not importing or enabling KGSL while Kbuild/API/firmware/DTS ownership risks remain unresolved.
- [ ] Next port step: adapt in-tree Kbuild/Kconfig and perform an isolated compile; no GPU node binding or config enablement yet.

## Follow-up audit — KGSL isolated build attempt (2026-12-23)

- [x] Rechecked the live repository branch list. It currently contains `main`, `kgsl-port-experiment`, and `kgsl-port-v2`. Both experiment branches already exist; do not create additional branches. Keep KGSL isolated and do not merge either branch into `main` until validation is complete.
- [x] Inspected the latest KGSL experiment workflow run #144 (run ID `51239162465`, branch `kgsl-port-experiment`, commit `5286e26c6ce3f17801f4dc27848082e8ada032df`). LLVM 23.1.8, Kconfig preparation, and the full ARM64 kernel link completed; `Image.gz` was generated.
- [ ] Run #144 failed at the post-link KGSL proof step. The workflow's assertions require `out/drivers/gpu/kgsl/msm_kgsl.o`, an archive member named `msm_kgsl.o`, and a KGSL symbol in `vmlinux`. The log shows the directory archive step but does not print the archive member list or which assertion failed. Therefore the attempt does **not** prove KGSL was linked into `vmlinux`.
- [x] Inspected the Qualcomm Kbuild: it declares the composite object `msm_kgsl.o` and its A6xx/GMU objects. The integration script converts the external-module Kbuild to an in-tree Makefile and removes the external-build forced-module block. This transformation is experimental and has not passed link verification.
- [ ] Next debugging action: make the CI print `out/drivers/gpu/kgsl/` contents, `llvm-ar t out/drivers/gpu/kgsl/built-in.a`, the KGSL-related `modules.order/modules.builtin` entries, and `llvm-nm` matches before asserting. Then fix the actual Kbuild integration issue rather than weakening the assertion.
- [ ] Audit whether the Qualcomm submodule's Kconfig, Kbuild, and source are compatible with the exact Linux 6.18 tree and SDM845 dependencies; compile success of the base kernel is not evidence of KGSL support.
- [ ] No KGSL device-tree binding, runtime probe, firmware loading, sysfs ABI, Android HWC/gralloc, or physical boot-to-home test has passed.

### Safety gate

The experiment build is compile-only and must never be packaged or flashed. The active `main` branch remains GPU-incomplete for the target ROM. Keep DRM MSM and KGSL hardware ownership mutually exclusive until a deliberate device-tree/driver ownership plan is reviewed. Do not claim the device will reach bootanimation or launcher until boot-chain, GPU/HAL, display, touch, and physical runtime tests pass.

## SDM845 GPU/GMU Device Tree cross-check (2026-12-23)

- [x] Inspected `sdm845.dtsi`: the GPU node is `gpu@5000000`, compatible `qcom,adreno-630.2`, with register names `kgsl_3d0_reg_memory` and `cx_mem`, GPU IRQ, Adreno SMMU, OPP table, GMU phandle and graphics-memory interconnect. This is the device-tree resource set that a KGSL/DRM driver must consume.
- [x] Inspected Beryllium common DTS: it enables `&gpu` and declares the ZAP shader firmware as `qcom/sdm845/beryllium/a630_zap.mbn`.
- [x] Cross-checked the user's vendor firmware inventory: it contains `a630_zap.mdt` and `a630_zap.elf` plus split `.b00/.b01/.b02`, and GMU/SQE files. The DTS firmware path/format does not directly match the raw vendor path shown by the user. This is a packaging/path question, not proof of a missing firmware file. Do not rename or rewrite the DT firmware path until the original vendor firmware symlink/firmware search path and the actual remoteproc/DRM/KGSL request path are inspected.
- [x] The GPU node is common to the SDM845 device tree; the Beryllium common DTS currently enables it. Both DRM MSM and the KGSL experiment could attempt to bind the same node. A single-driver ownership decision is mandatory; do not enable both on the same node.
- [ ] Inspect exact binding behavior and driver match tables for the pinned KGSL source and upstream DRM MSM. Determine whether the experiment's KGSL driver binds the existing `qcom,adreno-630.2` node without competing with DRM MSM.
- [ ] Validate GMU remoteproc/firmware handoff, Adreno SMMU, GPUCC power domain, interconnect, OPP and QFPROM requirements against the KGSL port.
- [ ] Confirm the vendor firmware mount/symlink and file lookup behavior before changing any `firmware-name`.
- [ ] No hardware GPU probe or Android graphics userspace test has been performed.

## Latest KGSL CI attempt #145

- [x] CI #145 / run `51241722312` checked out `kgsl-port-experiment` at `7ca847f2abb28e186d61886c07209a79e53c0ef4`; the KGSL preparation and source-invariant test steps passed.
- [ ] At last poll, the job was still running before compiler setup/build. No final result or artifact is claimed here.
- [ ] The preceding run #144's post-link check failed. Run #145 removed the invalid intermediate-object assertion; it must still prove the composite archive and final vmlinux symbols rather than merely compile the base kernel.


## CI #145 completed result — 2026-12-23

- [x] Run #145 (51241722312, commit 7ca847f2abb28e186d61886c07209a79e53c0ef4) passed LLVM 23.1.8 setup, ARM64 config checks, BakaSU source checks, and the complete kernel link; log shows vmlinux, Image.gz, and KGSL built-in.a were produced.
- [x] Artifact publication was skipped because the post-link KGSL assertion exited nonzero. This is not a successful KGSL validation and not a flashable build.
- [x] The failing inline assertion required the exact archive member msm_kgsl.o. That is not a robust test of Kbuild composite archive contents; run #145 did not print the archive member list, so do not assume the KGSL driver is fully linked.
- [x] The experiment branch subsequently added scripts/synthink/verify_kgsl_link.py, which prints all archive members and checks for KGSL/Adreno object members plus KGSL-defined symbols in final vmlinux.
- [ ] Re-run and inspect that verifier's complete output. If no KGSL object members or no KGSL-defined vmlinux symbols are found, fix Kbuild/Kconfig integration rather than weakening the verifier.
- [ ] Keep KGSL off main until the archive, symbols, DT binding, resource/firmware setup, Android UAPI and hardware tests pass.
- [ ] Boot-chain reconstruction and physical boot to Android bootanimation and launcher remain untested. Do not flash compile-only output; preserve the known-good 4.9 rollback.


## CI #145 failure analysis and verifier rerun (2026-12-23)

- CI #145 (run `51241722312`) completed the LLVM install, ARM64 configuration checks, kernel link, and `Image.gz` generation. It failed only after link, at the KGSL evidence assertion; artifact upload was skipped.
- Its executed workflow still used the old inline `llvm-ar t | grep -qx msm_kgsl.o` predicate. This assumes a specific intermediate object name and is not valid proof of how Kbuild archives a composite driver.
- The experiment branch now calls `scripts/synthink/verify_kgsl_link.py`; it prints the complete archive members and KGSL-named linked symbols and requires both. Added archive symbol-index output in commit `315181b897b74c95d5702eec7ba7b4eab569ac74`.
- CI #148 (run `51245739439`) was newly queued at update time. Its output will establish whether KGSL objects actually enter `built-in.a` and whether KGSL symbols survive into `vmlinux`.
- This is an isolated compile experiment only. No KGSL runtime probe, firmware load, userspace ABI validation, flashable boot image, or physical boot has been demonstrated.


## Latest verifier queue correction (2026-12-23)

- Run #148 was superseded/cancelled before compilation and produced no evidence.
- Existing branch verifier commit `1ca5931b` expanded symbol checks across `vmlinux`, `vmlinux.unstripped`, and `System.map`, while retaining the nonempty archive and KGSL/Adreno object-member requirements.
- Run #149 / `51245794506` was pending at the latest poll; no result is claimed.

## CI #145 exact failure and current verifier rerun (2026-12-23)

- [x] Re-inspected the complete CI #145 log (run `51241722312`, commit `7ca847f2abb28e186d61886c07209a79e53c0ef4`). The kernel completed its ARM64 link and generated `Image.gz` and `drivers/gpu/kgsl/built-in.a`.
- [x] The actual failing command was `llvm-ar t out/drivers/gpu/kgsl/built-in.a | grep -qx 'msm_kgsl.o'`. The archive was created, but the hard-coded member name did not match the archive's composite-object layout. This was a verifier failure after link, not evidence of a C compile error or a kernel-link failure.
- [x] The experiment branch's latest verifier is `scripts/synthink/verify_kgsl_link.py`. It enumerates archive members and accepts KGSL/Adreno-named objects, then checks KGSL-defined symbols in linked `vmlinux`, `vmlinux.unstripped`, and `System.map`. It fails closed if evidence is absent.
- [x] Verifier correction commit: `1ca5931beea0a456a07ec2f44e52b3e9910b1d6b`.
- [x] CI #149 (run `51245794506`) is running against that correction. Checkout, pinned KGSL preparation and source-invariant checks passed; full build and post-link diagnostics are pending.
- [ ] Require CI #149 archive-member and final-symbol evidence before marking KGSL compile/link validated.
- [ ] This remains compile-only. Do not flash or merge: DRM MSM/KGSL binding, vendor firmware lookup, OPP/voltage/bandwidth values, and Android KGSL/HWC compatibility remain unverified. Physical boot to bootanimation and homescreen has not occurred.

## CI #149 diagnosis and KGSL Kconfig dependency correction — 2026-12-23

- [x] CI #149 (`51245794506`, commit `1ca5931beea0a456a07ec2f44e52b3e9910b1d6b`) completed the ARM64 link and generated `Image.gz`, `vmlinux`, and an empty `drivers/gpu/kgsl/built-in.a`; strict verifier correctly rejected it.
- [x] Root cause: the KGSL Kconfig option depends on `NVMEM_QCOM_QFPROM || QCOM_QFPROM`. The fragment requested `CONFIG_NVMEM_QCOM_QFPROM=y` but omitted parent `CONFIG_NVMEM=y`; the QFPROM symbol is inside `if NVMEM`, so Kconfig discarded it and consequently discarded `CONFIG_QCOM_KGSL=y`.
- [x] Added `CONFIG_NVMEM=y` and `CONFIG_QCOM_KGSL_UPSTREAM=y` to the isolated experiment config. The upstream `drivers/video/Kconfig` already sources `drivers/gpu/Kconfig`; a temporary duplicate source insertion was reverted, so no duplicate Kconfig registration remains.
- [x] Workflow now explicitly fails early and prints relevant final .config lines if any required NVMEM/QFPROM/KGSL/upstream/governor setting is absent. Commit `0576495122e08b7820361a7480617dab1fdb40ac`.
- [ ] Re-run CI against the latest experiment commit; verify final .config first, then actual KGSL objects and linked symbols.
- [ ] Do not mark KGSL validated until nonempty object archive and symbols are confirmed. DRM/KGSL GPU-node ownership, ZAP firmware path, OPP/voltage/bandwidth, KGSL ioctl/sysfs ABI and Android HWC remain unresolved.
- [ ] No flashable boot image/ZIP and no physical test through POCO splash → Android bootanimation → launcher. Experiment artifacts remain non-flashable.

## GPU driver ownership audit — 2026-12-23

- [x] Compared pinned Qualcomm KGSL `adreno_match_table`/probe logic with upstream Linux 6.18 DRM MSM `dt_match`/probe logic.
- [x] Both drivers can match the SDM845 GPU node whose compatible list includes `qcom,adreno-630.2` and fallback `qcom,adreno`. KGSL explicitly chooses the `qcom,adreno` node when no legacy `qcom,kgsl`/`qcom,kgsl-3d0` node exists; DRM MSM also matches `qcom,adreno`.
- [x] This confirms a real GPU-node ownership conflict risk if both drivers are enabled unchanged.
- [ ] Do not simply disable `CONFIG_DRM_MSM`: MSM DRM also supplies the display/DSI pipeline needed to reach bootanimation. Investigate a controlled split in which KGSL owns the GPU node while DRM MSM retains the display controller, or use a known-good downstream binding arrangement.
- [ ] No change to device-tree `compatible` or DRM matching is approved until the display component graph and GPU probe path are traced and compile-tested.
- [ ] KGSL firmware path (`a630_zap.mbn` in DTS vs vendor `a630_zap.mdt/.elf/.b00...`) remains unresolved. No firmware rename/symlink assumption.
- [ ] Boot image/ramdisk/DTBO packaging and physical boot remain unverified; preserve known-good 4.9 rollback.

## KGSL in-tree build root cause and correction (2026-12-23)

- [x] CI #149 (run `51245794506`, commit `1ca5931beea0a456a07ec2f44e52b3e9910b1d6b`) completed ARM64 link and emitted `Image.gz`, but the strict verifier found `out/drivers/gpu/kgsl/built-in.a` empty (zero archive members). This is a real integration failure, not a verifier false positive.
- [x] Root cause identified in `scripts/synthink/prepare_kgsl_in_tree.py`: it transformed the upstream `Kbuild` text but wrote the transformed rules into `Makefile`, leaving the original `Kbuild` in place. Linux Kbuild prefers `Kbuild` over `Makefile`, so the untouched upstream external-build rule still forced `CONFIG_QCOM_KGSL=m`; the in-tree archive remained empty.
- [x] Corrected the preparation script to preserve the original as `Kbuild.external` and write the transformed in-tree rules back to the active `Kbuild`. The external `CONFIG_QCOM_KGSL=m` override is removed from the file that Kbuild actually reads.
- [x] Fix commit: `3b22e866aca5af886b39ff11831aed82e9f825d1` on `kgsl-port-experiment`.
- [ ] CI #154 (run `51248180532`) is queued for this fix; must prove non-empty `built-in.a`, KGSL/Adreno object members, and linked symbols.
- [ ] Even after compile/link passes, this is not runtime GPU validation. DRM MSM/KGSL node ownership, ZAP firmware resolution, OPP/power/bandwidth, Android vendor KGSL ABI/HWC and boot-chain packaging remain open.
- [ ] No boot.img/ZIP or physical boot test exists. Do not flash this experiment; POCO splash → Android bootanimation → launcher remains a required release gate.

## CI #149 — root cause and in-tree Makefile correction (2026-12-23)

- [x] CI #149 (run `51245794506`, commit `1ca5931beea0a456a07ec2f44e52b3e9910b1d6b`) completed compiler installation and AArch64 validation, then compiled the kernel to `Image.gz` but correctly failed the KGSL gate: `drivers/gpu/kgsl/built-in.a` had zero members.
- [x] Confirmed the pinned Qualcomm repository's top-level `Makefile` is an external-module wrapper (`all`, `modules_install`, and recursive `$(KERNEL_SRC)` calls), while `Kbuild` contains the actual `obj-$(CONFIG_QCOM_KGSL) += msm_kgsl.o` composite-object rules.
- [x] Updated `prepare_kgsl_in_tree.py` to preserve both upstream external-build files (`Kbuild.external`, `Makefile.external`) and install the transformed Kbuild object rules as the active in-tree `drivers/gpu/kgsl/Makefile`. It explicitly verifies the active composite-object rule exists.
- [x] Fix commit: `5d2a25d757f0c84bfaafd79e797bbbb8976d52ef` on `kgsl-port-experiment`; the workflow path filter starts a fresh validation run.
- [ ] CI rerun must prove non-empty `built-in.a`, KGSL/Adreno object members, and linked symbols before compile integration is accepted.
- [ ] GPU node ownership, actual vendor firmware resolution, OPP/voltage/bandwidth, Android KGSL ABI/HWC compatibility, boot image packaging and physical boot remain incomplete. No flashable artifact or successful bootanimation/home screen has been produced.

## CI #155 — in-tree KGSL Makefile rerun (2026-12-23)

- [x] Run #155 started on commit `5d2a25d757f0c84bfaafd79e797bbbb8976d52ef` (run ID `51248435936`, job `158301633594`).
- [x] Checkout, pinned KGSL preparation, boot-image inspector/BakaSU/Novatek invariant tests, legacy LLVM purge and build dependency installation passed.
- [ ] LLVM 23.1.8 installation is in progress; ARM64 config/build and the strict KGSL archive/symbol verifier have not run yet.
- [ ] No bootable image, recovery ZIP, or physical POCO F1 boot validation is available from this run.


## KGSL in-tree build failure diagnosis and next experiment — 2026-12-23

- [x] CI #149 (run 51245794506, commit 1ca5931beea0a456a07ec2f44e52b3e9910b1d6b) completed the ARM64 kernel link and generated Image.gz, vmlinux, and an empty drivers/gpu/kgsl/built-in.a.
- [x] The strict verifier correctly caught that no KGSL objects were compiled. This is a real integration/build-system failure, not a verifier naming issue.
- [x] Confirmed the Qualcomm submodule Kconfig declares QCOM_KGSL tristate with ARCH_QCOM and QFPROM dependency; CI's final .config assertions confirm CONFIG_QCOM_KGSL=y, NVMEM_QCOM_QFPROM=y and the msm-adreno-tz governor.
- [x] Confirmed top-level drivers/gpu/Makefile recurses into kgsl/ and the experiment preparation script converts the external Kbuild into an in-tree Makefile. The remaining uncertainty is how the composite object rule is interpreted during recursive Kbuild.
- [x] For the isolated compile experiment only, commit b04b971710b9ca5b6cb144d0dc5a25c45449e121 changes the prepared composite rule to obj-y += msm_kgsl.o. CI still independently requires CONFIG_QCOM_KGSL=y; this isolates whether the upstream tristate rule is the reason the archive is empty.
- [x] CI #156 (run 51248720121) was triggered on the updated experiment branch; it is pending at last check.
- [ ] Inspect CI #156: require actual KGSL source compile lines, non-empty KGSL archive members and final linked KGSL symbols. If compile errors arise, fix source compatibility rather than weakening checks.
- [ ] Keep branch isolated. Do not merge or flash. This forced obj-y is diagnostic only until the full Kconfig/Kbuild integration is understood and validated.
- [ ] Firmware path, GPU DT ownership (KGSL vs DRM MSM), OPP/regulator/interconnect values, vendor ioctl/sysfs ABI, HWC/gralloc, boot image/ramdisk/DTBO/AVB and physical boot remain unresolved. No bootanimation or homescreen test exists.

## Latest CI update — 2026-12-23

CI #156 (run `51248720121`) passed the clean LLVM 23.1.8 setup and entered compilation of the pinned KGSL candidate, then failed at the 6.17+ UBWC accessor due to a const-pointer mismatch. Source review also found that the accessor's inline stub returns `ERR_PTR(-EOPNOTSUPP)`; the candidate code must not treat that as a valid non-NULL pointer.

A guarded adaptation has been committed only to `kgsl-port-experiment` (preparing CI #158, run `51250663526`). It keeps the returned pointer const and routes error pointers to the existing legacy UBWC fallback. This has not yet passed a rebuild and is not integrated into `main`.



## KGSL compile evidence — CI #156 (2026-12-23)

CI #156 (run `51248720121`, candidate commit `b04b971710b9ca5b6cb144d0dc5a25c45449e121`) proves the pinned Qualcomm source is reached by the kernel's in-tree build: several KGSL objects were compiled, including debugfs, IOMMU, sync, pool, the msm-adreno-tz governor, and Adreno core. The build then failed in `adreno.c` because `qcom_ubwc_config_get_data()` returns a const pointer in Linux 6.18 while this KGSL revision declared a mutable pointer. This is a real source compatibility failure, not a missing archive member.

The experiment-only preparation script now applies a const-correct declaration and converts an `ERR_PTR` result to NULL before the existing optional-config handling. Retest run `51250800578` is pending. Until it passes the complete object/link verifier, no KGSL integration claim is made. Even a successful compile will not resolve the shared GPU-node ownership conflict with DRM MSM, firmware/GMU bring-up, Android KGSL ioctl/sysfs ABI, or physical boot-to-home validation.

## Newly confirmed GPU Device Tree ownership conflict — 2026-12-23

The SDM845 GPU node currently advertises `compatible = "qcom,adreno-630.2", "qcom,adreno"`. The pinned KGSL driver's `adreno_match_table` matches the fallback `qcom,adreno` string, while Linux 6.18 DRM MSM's `msm_gpu_match` also matches `qcom,adreno`. Beryllium common DTS enables this same GPU node. Therefore, enabling both `CONFIG_QCOM_KGSL=y` and `CONFIG_DRM_MSM=y` without an explicit ownership change allows both platform drivers to compete for the same GPU device; the first successful probe wins and the other driver cannot bind.

This is a confirmed integration blocker, not a cosmetic warning. DRM MSM is also responsible for the DPU/display pipeline, so disabling the whole DRM MSM driver is not an acceptable fix. Before any boot image:
- [ ] Keep DPU/display functionality intact while preventing DRM MSM's GPU component matcher from claiming the Adreno node when KGSL is selected, or implement an equally explicit single-owner design.
- [ ] Verify KGSL's modern component matching against the SDM845 GMU node and Adreno SMMU.
- [ ] Assert the final DTB and built-in driver configuration contain exactly one GPU-node owner.
- [ ] Confirm the Android vendor HWC/gralloc stack uses the KGSL ABI; this is the reason to prefer KGSL over a DRM-only GPU path.

No DTS or DRM source change has been applied yet; the ownership design must be implemented and compiled before device testing.



Follow-up: CI run `51250974852` stopped before compilation because the preparation script's mutable-pointer assertion also matched the const declaration as a substring. The check now compares the full tab-indented declaration. Retest run `51251086904` is queued; this remains a preparation-script validation correction, not evidence of a completed KGSL build.


## Const-storage compatibility finding (2026-12-23)

CI run `51251141053` passed source preparation and entered compilation. Several KGSL objects were compiled, but `adreno.c` failed when assigning the Linux 6.18 const UBWC config pointer into the upstream driver's mutable `void *ubwc_cfg_data` field. Source inspection shows this payload is only read in the pinned source. The isolated preparation script now changes the field to `const void *` and asserts the change. Retest `51254603349` is queued. This does not yet establish a successful KGSL archive or link; GPU-node ownership versus DRM MSM, firmware/GMU handoff, Android KGSL ABI and physical boot remain unresolved.


## Shared GPU node / display ownership gate (2026-12-23)

The Beryllium SDM845 DTS enables a single `&gpu` node with compatible `qcom,adreno-630.2` and the zap-shader child. Qualcomm KGSL's platform probe supports the standard `qcom,adreno` binding; DRM MSM also contains Adreno GPU support, while DRM MSM supplies the DPU/MDSS/DSI display path. This creates a driver-ownership gate that cannot be solved by simply disabling the whole DRM_MSM driver, because that risks removing the display pipeline needed to reach bootanimation and launcher. The port must identify a supported separation of display/KMS and GPU ownership, or use a compatible downstream architecture, before enabling KGSL on this node. No DT status/compatible change is made until that design is validated.

CI `51254717774` passed the corrected const UBWC field transformation and device/source invariants; compiler cleanup is still in progress. This is not yet a successful kernel build.


## 2026-12-23 — Latest KGSL compile follow-up
- CI #51254717774 reached KGSL compilation and found the Linux 6.18 CoreSight callback API change. The isolated experiment branch now adapts the pinned source callback via commit `176feeec5117313597b00110282c58feba9cfece`; CI #51257060386 is the validation run.
- This is recorded for traceability only. Do not merge KGSL yet: Adreno-vs-DRM MSM ownership, firmware handoff, linked-symbol validation, and physical Beryllium boot remain open gates.


## 2026-12-23 — KGSL link-stage finding (experiment only)
- CI #51257060386 reached final vmlinux linking and exposed duplicate A6xx global symbols between Qualcomm KGSL and DRM MSM. KGSL-side symbol namespacing is being tested only on the isolated experiment branch; it does not establish safe GPU ownership or runtime compatibility.
- Keep DRM MSM enabled for DPU/DSI display. KGSL is not merge-ready; firmware, DT probe ownership, boot packaging, and physical boot-to-home validation remain open.


## 2026-12-23 — Duplicate Adreno symbol evidence
- CI #51257060386 compiled Qualcomm KGSL objects but final vmlinux linking failed because KGSL and DRM MSM each define the same global Adreno symbols: `adreno_zap_shader_load`, `a6xx_fenced_write`, `a6xx_gmu_gx_is_on`, `a6xx_gmu_sptprac_is_on`, `a6xx_gmu_wait_for_idle`, `a6xx_gmu_remove`, `a6xx_hfi_init`, `a6xx_hfi_start`, and `a6xx_hfi_stop`. LLD diagnostics explicitly point to both `drivers/gpu/drm/msm/adreno` and `drivers/gpu/kgsl` definitions.
- The experiment CI has been narrowed to compile/archive KGSL objects independently, without linking them into vmlinux. This is compile validation only, not an integration or boot pass. `scripts/synthink/verify_kgsl_archive.py` checks archive completeness.
- Required architecture decision remains open: maintain DRM MSM DPU/DSI while selecting a non-conflicting Adreno GPU implementation, or prove a safe KGSL module route and its Android loading/packaging. Do not merge KGSL or disable DRM_MSM until this is solved.


## Re-audit against NGK and Akedore references — 2026-12-24

Reference pins reviewed:
- NGK: `Pierre2324/NGK_android_kernel_xiaomi_sdm845`, branch `s-caf`, commit `38e0073609646a2163a0b332d56f5b7c4f95ea37`.
- Akedore: `umrsrn1318/akedore-neo`, branch `akedore-neo`, commit `7cfa731cf96c72ccd5310c4cf476ab4147db987b`.
- Qualcomm KGSL candidate: `qualcomm-linux/kgsl`, commit `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473`.

### Reference findings

- [x] NGK board DTS files define the five board IDs used by this port: P0 v2 = 60, P0 v2.1 = 60, P1 v2.1 = 61, P2 v2.1 = 62, MP v2.1 = 69. The current five 6.18 DTBs preserve these IDs and carry the corresponding MSM revision.
- [x] NGK and Akedore 5.4 both use the legacy downstream `qcom,kgsl-3d0` GPU node with SDM845 GPU registers, IRQ 300, GMU, clocks, power domains, IOMMU and bus votes. These are useful hardware references, but are not copied as a second GPU node into the 6.18 tree.
- [x] The 6.18 Qualcomm KGSL candidate supports the standard upstream SDM845 binding: `qcom,adreno` GPU node plus `qcom,adreno-gmu` component. The current upstream `sdm845.dtsi` already provides the A630.2 GPU, GMU, SMMU, OPP and interconnect descriptions; Beryllium common DTS enables `&gpu` and supplies the `zap-shader` memory-region.
- [x] The 6.18 design keeps `CONFIG_DRM_MSM=y` for DPU/DSI display, while the AnyKernel installer writes `msm.skip_gpu=1` so DRM MSM does not register its Adreno GPU driver. Qualcomm KGSL then owns the Adreno node. The DRM MSM source confirms its MDP/DPU/DSI registration remains separate from the skipped GPU components.
- [x] Akedore documents its standard build as stock GPU 710 MHz and 803 MHz as an experimental overclock. The 6.18 DTS retains the upstream 710 MHz ceiling; no speculative 803/844 MHz OPP or voltage table is copied.
- [x] The 6.18 DTS uses the standard GMU/SMMU/OPP bindings instead of adding a duplicate legacy `qcom,kgsl-3d0` node. This avoids competing GPU platform devices at the same register range.

### Current implementation and CI correction

- [x] Added a source regression test for the standard A630.2 GPU/GMU binding, KGSL match table, `msm.skip_gpu=1`, and retained DRM display path.
- [x] Build #259 reached the end of kernel link and generated `Image.gz`/ `vmlinux`; it failed only because `verify_kgsl_archive.py` incorrectly required an archive member literally named `msm_kgsl.o`. The archive contains the KGSL core/A6xx object members individually.
- [x] Corrected the archive validator to check the required KGSL core, A6xx, GMU, HFI, ringbuffer and sysfs object members, then count KGSL symbols.
- [ ] New Build #261 and KGSL link-check #16 must pass the corrected archive and final-vmlinux symbol checks.
- [ ] Five final DTBs must pass the inline board/panel/touch/GPU/GMU/IOMMU/OPP/ZAP validation, then the Chimera-style AnyKernel3 ZIP must pass archive-layout and checksum tests.
- [ ] Physical probe, GMU/SQE/ZAP firmware startup, vendor KGSL ioctl/sysfs/HAL compatibility, bootanimation and launcher remain unverified.

Reference source URLs:
- https://github.com/Pierre2324/NGK_android_kernel_xiaomi_sdm845/tree/38e0073609646a2163a0b332d56f5b7c4f95ea37
- https://github.com/umrsrn1318/akedore-neo/tree/7cfa731cf96c72ccd5310c4cf476ab4147db987b
- https://github.com/qualcomm-linux/kgsl/tree/9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473


## CI #16 link evidence and #17 correction — 2026-12-24

- [x] Qualcomm KGSL compiled and linked built-in: 84 archive members, 570 KGSL symbols in `vmlinux.unstripped`, 569 in `vmlinux`, and 559 System.map entries.
- [x] Built-in `msm.skip_gpu` parameter exists in vmlinux and the DRM MSM Adreno probe/registration gate passed source/link checks.
- [x] CI #16's remaining failure was not KGSL compile/link; it was stale checks for obsolete EBBG/Tianma DTB filenames. KGSL workflow #17 now builds/checks the current five Tianma board DTBs.
- [ ] ZAP DTB validation and recovery packaging must pass on Build #262.
- [ ] Firmware loading (A630 GMU/SQE/ZAP), KGSL sysfs/ioctl behavior, vendor gralloc/HWC compatibility and real boot remain pending.
