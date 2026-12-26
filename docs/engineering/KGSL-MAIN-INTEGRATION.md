# KGSL SDM845 integration status

Updated: 2026-12-23
Target: POCO F1 / Beryllium / SDM845
Source pin: Qualcomm KGSL 9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473

## Moved to main

- [x] Qualcomm KGSL source is referenced from main as a pinned Git submodule.
- [x] Kernel GPU Kconfig and Makefile expose the KGSL directory to Kbuild.
- [x] Linux 6.18 compatibility preparation and archive verification scripts are included.
- [x] GPU/display split source regression tests are included.
- [x] A separate experimental Beryllium config enables KGSL for compile/link CI only.
- [x] A dedicated main-branch CI workflow builds the KGSL + DRM MSM candidate and publishes evidence artifacts.

## Proven by earlier experiment CI

- [x] Qualcomm KGSL source compiled into an 84-object archive.
- [x] Combined KGSL + DRM MSM vmlinux link passed in experiment CI #180/#182.
- [x] Both Beryllium panel DTBs passed static panel/touch source checks in the earlier experiment build.

## Not yet proven

- [ ] This transplanted main-branch build must rerun successfully.
- [ ] Runtime GPU node ownership and msm.skip_gpu=1 boot-parameter activation.
- [ ] GMU, SQE and ZAP firmware loading on the target ROM.
- [ ] Android vendor KGSL ioctl/sysfs ABI and GPU HAL compatibility.
- [ ] GPU OPP/voltage/bandwidth values.
- [ ] Boot image/DTBO/AVB reconstruction and recovery ZIP.
- [ ] Physical POCO splash -> Android bootanimation -> launcher/home validation.

## Safety gate

The production synthink_beryllium.config is not changed to enable KGSL. The separate experiment config and CI artifact are compile/link candidates only. Do not flash them until runtime ownership, firmware, boot-chain and physical boot gates pass.


## KGSL branch consolidation review — 2026-12-23

- [x] Compared `kgsl-port-experiment` against current `main`: the experiment branch is 276 commits ahead and 80 behind. A whole-branch merge is unsafe because it contains a large divergent history.
- [x] Compared `kgsl-port-v2` against current `main`: it is 7 commits ahead and 76 behind. Its useful static candidate-audit script was missing from main and has been copied to `scripts/synthink/audit_kgsl_candidate.py`.
- [x] Confirmed the boot-chain audit workflow and its inspector/collector test tooling already exist on main; the stock-evidence workflow was retargeted from the old experiment branch to main.
- [x] Preserved the newer main versions of existing KGSL, LLVM, DTS, BakaSU and porting-status files rather than overwriting them with older branch snapshots.
- [x] Kept the KGSL source pin and compile/link candidate configuration on main. No extra branch was created.
- [ ] Main-branch KGSL compile/link CI run 51302352115 must finish successfully before declaring the transferred integration validated.
- [ ] The experiment branch's historical CI results and documentation are not physical boot proof. Actual POCO F1 bootanimation and HOME remain unverified.
- [ ] Branch deletion is pending final CI review; do not delete either KGSL branch until the main-branch run is green and all branch-only files have been accounted for.



## Main-only continuation update — 2026-12-23

- [x] Repository branch search now returns only `main`. Continue all future work on `main`; do not recreate deleted experiment branches.
- [x] Main KGSL CI run `51302352115` completed successfully. Its 8 job steps passed, including source pin/regression checks, KGSL compile/archive checks, combined vmlinux link verification, built-in GPU parameter symbol check, and artifact upload.
- [ ] Runtime single-owner binding between KGSL and DRM MSM is still not verified on the phone.
- [ ] GMU/SQE/ZAP firmware loading, vendor KGSL ioctl/sysfs ABI, Android GPU HAL, and exact OPP/voltage/bandwidth remain unverified.
- [ ] Boot image/DTBO/AVB packaging and physical boot remain blocked. Do not flash the compile/link artifact.
- [ ] The required device acceptance remains POCO splash → Android bootanimation completes → launcher/HOME foreground, with working display and touch. No such evidence has been captured.

## Production safety guard and latest main build — 2026-12-23

- [x] Main LLVM/kernel build #248 (run `51309852988`) passed all 13 steps and published Image.gz, both panel DTBs and panel-specific Image.gz-dtb payloads.
- [x] Independent artifact acceptance #1 (run `51310467807`) passed the downloaded build artifact checks.
- [x] Added `scripts/synthink/check_beryllium_config_safety.py` and its unit tests. The guard enforces that production `synthink_beryllium.config` keeps `CONFIG_QCOM_KGSL` and `CONFIG_QCOM_KGSL_UPSTREAM` disabled until runtime ownership, firmware and vendor graphics ABI are validated, while the isolated experiment config explicitly enables both for compile/link CI.
- [x] The KGSL link workflow now runs this config-boundary test before compiling the experimental candidate.
- [ ] The new KGSL workflow run triggered by the guard changes must finish before its result is recorded.
- [ ] Runtime KGSL/DRM GPU-node ownership, GMU/SQE/ZAP firmware, Android KGSL ioctl/sysfs ABI, GPU HAL and OPP/bandwidth remain open.
- [ ] No flashable boot image or physical boot-to-home result exists yet. A successful link or artifact audit is not a device boot test.
- [ ] All future work stays on `main`; do not recreate deleted branches.


## Linux 6.18 KGSL compile audit — 2026-12-27

- The first dedicated KGSL build reached the downstream KGSL compile and failed at `kgsl_pwrscale.c` because `hrtimer_init()` had no declaration. The source used the hrtimer API without including `<linux/hrtimer.h>`; that include is now explicit and covered by a regression test.
- The same build reported a dead `done` label in `kgsl_bus.c`, two format-type warnings in `kgsl_pwrctrl.c`, and Clang fallthrough warnings. The dead label was removed, the format specifiers now match `unsigned long`/`long`, and intentional switch fallthroughs now use the kernel `fallthrough;` annotation.
- These are source-level fixes for the observed build output. A successful full KGSL compile/link is still pending; do not treat this patch as a successful build until the next CI run completes.
