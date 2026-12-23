# KGSL branch consolidation audit

Updated: 2026-12-23
Repository: https://github.com/synarwars/SynThink-6.18
Target: POCO F1 / Beryllium / SDM845

## Branch comparison

At the latest comparison:
- `kgsl-port-experiment`: 276 commits ahead and 85 behind `main`.
- `kgsl-port-v2`: 7 commits ahead and 81 behind `main`.

Both are divergent histories; neither should be merged wholesale. No additional branches were created during this consolidation.

## Missing files brought to main

The following files were absent from `main` and have now been copied from the experiment branch:
- `.github/workflows/beryllium-stock-evidence.yml`
- `device-evidence/stock-boot-chain-manifest.json`
- `docs/engineering/BOOT-READINESS.md`
- `docs/engineering/PROGRESS-2026-12-23.md`

The Beryllium boot-chain audit workflow and the recovery/runtime evidence workflows and their scripts were already present on main from the preceding migration. The KGSL source pin, Kconfig/Kbuild wiring, preparation and verification scripts, GPU/display regression test, separate experiment config and main KGSL CI workflow were also already present.

Consolidation commit for the four missing files: `4ec9e9a30f0605879063c8feb9dde6caf3242c7d`.
This audit record: `c222a28b07135d46ee3e90274bf21b30a91bacef`.

## Reviewed but deliberately not copied wholesale

- `.github/workflows/llvm-toolchain.yml`: main has newer packaging and artifact-gate logic; replacing it with the experiment copy would regress main.
- `arch/arm64/configs/synthink_beryllium.config`: the experiment version contains KGSL enablement intended for the experiment. Keep production config separate and use the dedicated KGSL experiment config for compile/link checks.
- `arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi`: byte-identical between the audited experiment head and main.
- KGSL/Adreno audit and porting documents: main's newer/current copies were retained rather than overwritten with divergent historical snapshots.
- `kgsl-port-v2` adds `scripts/synthink/audit_kgsl_candidate.py`, but that script asserts the pre-integration state (KGSL must not be linked from `drivers/gpu/Makefile` and DTS must still request the old `a630_zap.mbn`). Those assertions are stale for the current main integration, so the script was not copied as a passing test.

The generic `include/asm-generic` and `include/clocksource` headers inspected from the branches are already present in main; no kernel-header source was omitted. The earlier recursive-tree listing was truncated by GitHub and was not treated as proof of missing files.

## Validation evidence and limits

- Experiment CI #238 (run `51294471257`) reported successful KGSL archive compilation, combined KGSL + DRM MSM vmlinux link, built-in `msm.skip_gpu` parameter/source checks, and static Beryllium DTB/artifact gates.
- This is compile/link/static artifact evidence only. It does not prove runtime GPU-node ownership, GMU/SQE/ZAP firmware loading, Android KGSL ioctl/sysfs and GPU HAL compatibility, or physical boot.
- Main KGSL CI run `51302352115` was still in progress at the last check; its final configuration/build and post-link gates must finish before the transplanted main workflow is considered green.
- Boot image/DTBO/AVB reconstruction, flashable recovery ZIP, and physical POCO splash -> Android bootanimation -> launcher/home remain unverified. Do not flash a compile-only artifact.

## Branch cleanup

- Both experiment branches remain present; neither has been deleted.
- Keep them until the main KGSL CI result is final and the main tree is verified. Delete only after that check; do not force-merge their divergent histories.
