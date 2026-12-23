# Beryllium runtime evidence collection

This is a read-only capture helper for a POCO F1 that has already booted Android using the candidate SynThink 6.18.70 kernel. It does not flash, write partitions, alter boot arguments, or change system settings.

## Capture from Android

1. Download `scripts/synthink/collect_runtime_evidence.sh` to `/sdcard/Download/`.
2. Boot the candidate kernel and wait until the launcher is visible and touch works.
3. Run from Termux:

```sh
su -c 'sh /sdcard/Download/collect_runtime_evidence.sh /sdcard/Download/SynThink-runtime-evidence'
```

The script collects only:
- device codename and boot/service state;
- `uname -a` (the validator requires Linux 6.18.70);
- the resumed activity and resolved HOME component;
- SurfaceFlinger display entries;
- BootAnimation-only logcat lines (not general app logcat);
- filtered kernel boot/GPU/display/touch diagnostics, with MAC addresses redacted;
- touchscreen-related input-device lines.

Expected output files:
`getprop.txt`, `uname.txt`, `kernel-cmdline.txt`, `gpu.txt`, `activity.txt`, `home-resolver.txt`, `surfaceflinger.txt`, `logcat.txt`, `dmesg.txt`, and `input-devices.txt`.

The GPU evidence is deliberately minimal: only `msm.skip_gpu` arguments are retained from `/proc/cmdline`, plus presence of `/dev/kgsl-3d0`, `/sys/class/kgsl/kgsl-3d0`, the bound `kgsl-3d0` platform driver, and `/dev/dri/card0`. Other boot arguments are not exported.

## CI acceptance

Place all ten files under `device-evidence/runtime/` on `kgsl-port-experiment`, then run the **Beryllium runtime boot-to-home acceptance** workflow. It checks all of the following from the captured session:
- device codename is `beryllium`;
- running kernel release is `6.18.70` (a capture from the 4.9 rollback kernel is rejected);
- Android reports `sys.boot_completed=1`;
- SurfaceFlinger is running and reports an active/connected display;
- a BootAnimation completion message was observed in logcat and its service is now stopped;
- the resolved HOME activity is the foreground/resumed activity;
- a touchscreen input device is present;
- the effective kernel command line contains exactly one `msm.skip_gpu=1` argument;
- `/dev/kgsl-3d0`, its sysfs device, the bound `kgsl-3d0` platform driver, and `/dev/dri/card0` are present;
- no fatal kernel panic/oops/watchdog signature appears in captured dmesg.

The workflow now fails closed when no evidence directory is present; a green parser-test section alone is not an acceptance pass. A passing report supports that the captured session reached Android HOME. It is not a long-duration stability test and does not certify a flash package.

## Public-repository privacy warning

The repository is public. The helper intentionally filters logcat, dmesg, and kernel command-line data, but inspect the generated text files before committing them. Do not upload boot/vendor_boot/DTBO images, full unfiltered logcat, account data, serial numbers, or private keys to this repository. If any capture contains information you do not want public, do not commit it; share only a reviewed, redacted capture through a private channel instead.

## If the phone stops at the POCO logo

This Android collector cannot run when Android has not started. Do not claim boot success from CI compilation. Preserve the working 4.9.337-Chimera-V4 rollback. A failed candidate boot needs recovery-side pstore/last_kmsg and the exact boot/DTBO evidence before the next boot-chain change is selected.


## Recovery capture when the candidate stops at the POCO logo

The Android runtime collector cannot run if Android never starts. In that case, use the separate recovery collector after returning to TWRP/OrangeFox. It reads pstore/ramoops and optional `/proc/last_kmsg`, and keeps recovery's own `dmesg` in a separate file so it is never mistaken for the failed kernel's log.

1. Before testing a candidate, keep the working 4.9.337-Chimera-V4 boot/recovery route available. Do not erase the known-good boot image.
2. Download `scripts/synthink/collect_recovery_failure_evidence.sh` from this branch to `/sdcard/Download/` while Android/recovery file access is available.
3. If the candidate stops at the POCO logo, return to recovery without repeatedly retrying the candidate.
4. In the recovery terminal, run as root:

```sh
sh /sdcard/Download/collect_recovery_failure_evidence.sh /sdcard/Download/SynThink-boot-failure
```

5. Inspect `/sdcard/Download/SynThink-boot-failure.tar.gz` before sharing it. The archive contains pstore/last_kmsg when available, recovery context, a partition-name listing and filtered recovery dmesg; it does not contain raw partition images.
6. Share the reviewed archive privately in the ChatGPT conversation. Do not commit pstore, boot images, vendor_boot, DTBO, vbmeta or full logs to this public repository.

If pstore/last_kmsg is empty, the report will say BLOCKED/INCONCLUSIVE. Recovery dmesg alone cannot identify the previous kernel's panic or prove where it stopped. In that case, the next safe step is to capture the real boot-chain metadata/partition bytes through a private channel, not to guess at another kernel patch.

The collector's CI tests use a temporary pstore fixture and a mocked root check. They verify that missing glob matches and empty files do not abort Android `/system/bin/sh`, that only non-empty console/dmesg ramoops files are copied, and that recovery dmesg is kept separate.


## Read-only stock boot-chain dump for safe packaging analysis

The known-good ROM `boot.img` is needed to preserve the exact boot header and ramdisk when preparing a candidate. This helper dumps only the boot-chain partitions to the phone's Download folder; it never writes to a block device.

1. Download `scripts/synthink/collect_boot_chain_images.sh` to `/sdcard/Download/`.
2. Run from Termux with root:

```sh
su -c 'sh /sdcard/Download/collect_boot_chain_images.sh /sdcard/Download/SynThink-boot-chain-evidence'
```

It requires `boot` and `dtbo` by-name partitions and captures `vendor_boot`, `vbmeta`, and `vbmeta_system` only if present. It records device/slot/verified-boot metadata and SHA-256 hashes, then creates `SynThink-boot-chain-evidence.tar.gz`.

**Do not commit this archive or any partition image to the public repository.** Inspect and share it privately in this conversation so the exact boot header, ramdisk, DTBO table and optional AVB chain can be checked before any boot-image repackaging. No candidate boot.img or recovery ZIP should be built from guessed offsets or a generic device template.
