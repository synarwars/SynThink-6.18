# KGSL branch consolidation audit

Updated: 2026-12-23
Repository: https://github.com/synarwars/SynThink-6.18
Target: POCO F1 / Beryllium / SDM845

## Branch comparison

- `kgsl-port-experiment`: 276 commits ahead and 80 behind `main` at the audit snapshot. This is a divergent work branch, not safe for wholesale merge.
- `kgsl-port-v2`: 7 commits ahead and 76 behind `main`. Its remaining delta includes unrelated clocksource header additions; these were not copied.
- No additional branches were created during this consolidation.

## Missing files brought to main

The following files were absent from `main` and have now been copied from the experiment branch:

- `.github/workflows/beryllium-stock-evidence.yml`
- `device-evidence/stock-boot-chain-manifest.json`
- `docs/engineering/BOOT-READINESS.md`
- `docs/engineering/PROGRESS-2026-12-23.md`

The Beryllium boot-chain audit workflow was already present on main from the prior migration. The main branch also already contains the recovery-failure and runtime-acceptance workflows and their collectors/validators.

Consolidation commit: `4ec9e9a30f0605879063c8feb9dde6caf3242c7d`.

## Reviewed but deliberately not copied wholesale

- `.github/workflows/llvm-toolchain.yml`: main has newer packaging and artifact-gate logic; replacing it with the experiment copy would regress main.
- `arch/arm64/configs/synthink_beryllium.config`: the experiment config contains KGSL enablement intended for the isolated experiment. Keep production config separate; use the dedicated KGSL experiment config for compile/link checks.
- `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi`: byte-identical between the audited experiment head and main at the time of comparison.
- KGSL/Adreno audit and porting documents: retained main's current copies rather than overwriting newer main documentation. The branch's latest evidence is summarized below and the transferred progress file preserves the experiment history.

The KGSL Kconfig/Makefile wiring, pinned Qualcomm KGSL submodule, preparation/verification scripts, GPU/display source regression test, dedicated experiment config and main CI workflow were already present on main before this audit.

## Validation evidence and limits

- Experiment CI #238 (run `51294471257`) reported successful KGSL archive compilation, combined KGSL + DRM MSM vmlinux link, built-in `msm.skip_gpu` parameter/source checks, and static Beryllium DTB/artifact gates.
- This is compile/link/static artifact evidence only. It does not prove runtime GPU-node ownership, GMU/SQE/ZAP firmware loading, Android KGSL ioctl/sysfs and GPU HAL compatibility, or physical boot.
- The transplanted main KGSL CI run `51302352115` was still in progress at the audit check; its configuration/build and post-link gates must finish before treating the main workflow as green.
- Boot image/DTBO/AVB reconstruction, flashable recovery ZIP, and physical POCO splash -> Android bootanimation -> launcher/home remain unverified. Do not flash a compile-only artifact.

## Branch cleanup

- Both experiment branches were retained during this audit; neither was deleted.
- Delete only after reviewing the main-branch CI result and confirming all desired files are present on main.
