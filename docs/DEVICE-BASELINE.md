# Device baseline — POCO F1 (beryllium)

Captured from user-supplied Termux output on 2026-12-22. These are observations of the currently running ROM/device, not assumptions about every beryllium ROM.

## Partition map observed

Relevant entries under `/dev/block/bootdevice/by-name/`:

| Name | Block target |
|---|---|
| boot | /dev/block/sde45 |
| dtbo | /dev/block/sde37 |
| system | /dev/block/sde48 |
| vendor | /dev/block/sde47 |
| cust | /dev/block/sda18 |
| userdata | /dev/block/sda21 |
| cache | /dev/block/sda20 |

No `super` symlink exists in this by-name directory.

## Filesystem and mount observations

`blkid` reported:
- system: ext4, LABEL `/`, UUID `dca098df-040b-5be8-b655-92929a4627dc`
- vendor: ext4, UUID `69c67822-dff6-438e-b5e9-45c326f2d985`

Observed mounts from `/proc/mounts`:
- physical `system` mounted as root `/`, ext4, read-only.
- physical `cust` mounted at `/system_ext`, ext4, read-only.
- physical `vendor` mounted at `/vendor`, ext4, read-only.

The active fstab file found was `/vendor/etc/fstab.qcom`. Its first-stage entries include:
- `/dev/block/by-name/system` → `/system`, ext4, `wait,first_stage_mount`
- `/dev/block/by-name/cust` → `/system_ext`, ext4, `wait,first_stage_mount`
- `/dev/block/by-name/vendor` → `/vendor`, ext4, `wait,first_stage_mount`

The runtime mount output shows system-as-root behavior (system mounted at `/`). The fstab source uses the `/system` mount-point syntax; retain the ROM's existing boot/init implementation and verify first-stage mount behavior rather than rewriting fstab based only on this note.

## Storage design decision for this port

- Target the currently observed physical, non-dynamic partition layout.
- Do not introduce Dynamic Partitions or a `super` partition.
- Keep ext4 support enabled.
- Keep system, vendor, and cust/system_ext as separate physical partitions.
- Treat userdata/cache ext4 and F2FS entries as filesystem support requirements; actual selected format depends on the installed ROM.

## Boot-chain observations

- boot and dtbo are separate physical partitions.
- This does not establish boot image header version, page size, cmdline, DTB placement, DTBO contents, AVB/vbmeta policy, or recovery packaging. Those still require inspection before producing a flashable image.

## Porting priorities

1. Establish a reproducible upstream Linux 6.18.y baseline and record exact tag/commit.
2. Audit SDM845 and beryllium DTS/DTBO support.
3. Validate boot chain and first-stage mount compatibility with this ROM.
4. Validate display/DRM/DSI and panel initialization.
5. Validate both touchscreen variants/controllers (NVT and FTS) and DT2W.
6. Validate thermal, CPU/GPU, storage, suspend/resume and stability.
7. Stage BakaSU source/config during the build phase; validate Manager detection and root behavior after the base port is bootable and testable.

## Evidence boundary

This file records only facts visible in the supplied command output. It does not claim that the kernel source has been imported, that a 6.18 build succeeds, or that any new kernel image is safe to flash.
