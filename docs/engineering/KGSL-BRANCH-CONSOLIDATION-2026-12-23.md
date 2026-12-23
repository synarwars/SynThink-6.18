# KGSL branch consolidation — 2026-12-23

This file records the audit and selective migration from `kgsl-port-experiment` and
`kgsl-port-v2`. It is deliberately kept outside README.

## Mainline state

- [x] Qualcomm KGSL source is pinned as a submodule at
  `qualcomm-linux/kgsl` commit `9ae39989ab1fe8e2bbcbd5245a0dc1e353e72473`.
- [x] Main has the KGSL Kconfig/Kbuild integration candidate, the in-tree
  preparation script, archive/link verifiers, built-in `msm.skip_gpu`
  parameter verifier, and GPU/display split source regression test.
- [x] The compile experiment configuration remains separate from the normal
  production Beryllium configuration. Do not enable KGSL in the production
  configuration until runtime GPU ownership and Android ABI are proven.
- [x] Added a dedicated `KGSL SDM845 integration link check` workflow on main.
- [x] Migrated the fail-closed Beryllium boot-chain audit workflow.
- [x] Migrated recovery-side pstore/last_kmsg collection and previous-boot
  failure analysis workflow.
- [x] Migrated Android runtime evidence collection and boot-to-home acceptance
  workflow.
- [x] Migrated read-only boot-chain dump helper, boot/bootconfig argument
  validators, runtime acceptance validator, regression tests, and operating
  instructions under `scripts/synthink/` and `docs/engineering/`.
- [x] Latest migration commits:
  - `c33fc524b56e2ebe34956194a452926603a266b2` — 18 files migrated.
  - `e35562d599be06deac5a452531b6a4ac55a24c56` — fail-closed boot-chain audit workflow.

## CI status at consolidation

- [ ] KGSL link-check run `51302352115` was still in progress when checked.
  It is a compile/link candidate check, not a physical boot test.
- [ ] LLVM build run `51303988007` was in progress after evidence-tool migration.
- [ ] Recovery analysis run `51303988192` was in progress; no previous-boot
  pstore/last_kmsg was supplied to CI.
- [ ] Runtime acceptance run `51303988158` was in progress; no real device
  runtime evidence directory was supplied to CI.

A passing parser/test step is not proof that the phone booted. An absent evidence
directory must remain BLOCKED, not be reported as a boot success.

## Explicitly not complete

- [ ] No verified POCO F1 boot of this Linux 6.18.70 candidate has been
  demonstrated.
- [ ] No real candidate capture proves POCO splash -> Android bootanimation ->
  foreground launcher/HOME.
- [ ] No physical runtime proof yet for KGSL probe/binding, vendor ioctl/sysfs
  ABI, Adreno 630 GMU/SQE/ZAP startup, OPP/frequency behavior, or SurfaceFlinger
  GPU composition.
- [ ] The effective boot arguments still need to be verified from the actual
  boot.img/vendor_boot/bootconfig; the expected `msm.skip_gpu=1` must not be
  assumed active merely because the kernel parameter is linked.
- [ ] The previously supplied DTBO dump was zero-filled and is not usable for
  DTBO selection or packaging decisions. Re-capture and hash-check the real
  partition before any boot-image reconstruction.
- [ ] Bootloader/AVB state has been observed locked. No candidate boot image or
  recovery ZIP is approved for flashing. Preserve the working
  `4.9.337-Chimera-V4` rollback.

## Deliberately held back from migration

- The branch-specific stock boot evidence manifest and its workflow were not
  copied. The recorded boot-image hash conflicts with previously captured
  evidence, and the DTBO record itself describes a zero-filled dump. Do not
  promote inconsistent binary metadata into main until the source archive is
  reconciled.
- The full experiment-branch `llvm-toolchain.yml` was not copied. Its
  artifact gate requires `CONFIG_QCOM_KGSL=y` in the main build configuration,
  while its experiment configuration also changes production config
  assumptions. Main keeps the production config conservative and uses a
  separate KGSL compile/link workflow.
- The old v2 static audit script was not copied because its assertions describe
  the pre-integration state (KGSL not linked in-tree); it is stale after the
  mainline Kconfig/Kbuild integration.
- Unrelated clocksource header additions from v2 were not copied because they
  are not KGSL-specific and were not established as required by the current
  main build.

## Branch cleanup

The two source branches still exist at the time of this audit:
- `kgsl-port-experiment` — tip `4c0799e18fde617bd53309e0a75fca3fa21915d5`.
- `kgsl-port-v2` — tip `fdb73be4de9d78aaf772e1250c961abc8f784afa`.

Their histories are divergent from main; do not merge the branches wholesale.
The unique, relevant runtime/boot evidence tools have been migrated. Keep the
branches until the mainline CI runs above finish and the remaining held-back
items are either intentionally discarded or reconciled. Branch deletion must
be performed from GitHub's Branches page; the available repository connection
can inspect/update refs but does not expose a delete-ref operation.
