# SynThink 6.18 — Porting project notes

## Upstream baseline

- Project target: Xiaomi POCO F1 (beryllium), Qualcomm Snapdragon 845 / SDM845.
- Initial upstream source import target: Linux stable **v6.18.70**.
- Upstream source archive: https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.18.70.tar.xz
- Import workflow: `.github/workflows/import-linux-6.18.yml`.
- The workflow imports the complete upstream source archive into the repository root and commits it to `main`. It is pinned to v6.18.70 for reproducibility; bump the version and archive URL together when deliberately updating the baseline.

## Device facts captured from user-provided Termux output (2026-12-22)

See [DEVICE-BASELINE.md](DEVICE-BASELINE.md) for the full command-derived record.

- Physical, non-dynamic partition layout; no `super` symlink was found.
- `system` is ext4 at `/dev/block/sde48`; runtime mount is root `/`.
- `vendor` is ext4 at `/dev/block/sde47`, mounted at `/vendor`.
- `cust` is ext4 at `/dev/block/sda18`, mounted at `/system_ext`.
- `boot` is `/dev/block/sde45`; `dtbo` is `/dev/block/sde37`.
- Active fstab observed: `/vendor/etc/fstab.qcom`.
- The fstab declares first-stage mounts for system, cust/system_ext, and vendor.

## Porting sequence

1. Import and identify the exact upstream source revision.
2. Audit upstream SDM845 and beryllium device-tree support before changing code.
3. Record boot image header, DTB/DTBO, cmdline, and ROM compatibility requirements.
4. Establish a minimal reproducible SDM845 build before adding device-specific changes.
5. Validate display/DSI and panel bring-up.
6. Validate NVT and FTS touch paths and DT2W independently.
7. Validate suspend/resume, thermal, CPU/GPU, storage, and interactive performance.
8. Stage BakaSU source/config and validate all Manual Hooks during the reproducible build phase; validate Manager detection and root behavior only after the base kernel boots.

## Important

The source-import workflow is not a kernel build workflow. A successful import proves that the upstream source tree was copied and committed; it does not prove that the kernel builds, boots, or is safe to flash.
