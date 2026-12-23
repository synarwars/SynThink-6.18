# Beryllium recovery ZIPs: NVT and FTS

## Panel/touch mapping

| Recovery ZIP | Display panel DTB | Touch controller node | I2C address | Build payload |
|---|---|---|---:|---|
| NVT | Tianma / Novatek NT36672A | `novatek,nt36672a-ts` | `0x01` | `synthink-package/tianma/Image.gz-dtb` |
| FTS | EBBG / FT8719 | `focaltech,ft8719` | `0x38` | `synthink-package/ebbg/Image.gz-dtb` |

Mapping is taken directly from the two compiled DTS variants:
- `sdm845-xiaomi-beryllium-tianma.dts`: Tianma FHD panel + Novatek NT36672A touchscreen at I2C address `0x01`.
- `sdm845-xiaomi-beryllium-ebbg.dts`: EBBG FT8719 panel + FocalTech FT8719 touchscreen at I2C address `0x38`.

**NVT ZIP = Tianma DTB. FTS ZIP = EBBG DTB.** Do not cross-flash these variants. The currently recorded handset panel is Tianma, so the NVT package is the matching candidate if that panel remains installed.

## Installer behavior

Both packages fetch the upstream osm0sis AnyKernel3 installer core at packaging time; the upstream revision is not currently pinned. Each ZIP:
- identifies the target as `beryllium`;
- targets only `/dev/block/bootdevice/by-name/boot` with non-A/B handling;
- dumps the currently installed boot image and repacks it with the selected `Image.gz-dtb`;
- retains the existing ramdisk and uses detected ramdisk compression;
- sets `PATCH_VBMETA_FLAG=0` (does not modify vbmeta);
- does not write DTBO, vendor_boot, vbmeta, or other partitions.

## CI release checks

The packaging workflow is `.github/workflows/beryllium-recovery-zips.yml`. It runs after a successful LLVM kernel build on `main`, or can be manually dispatched with a successful main-branch build run ID. It downloads the exact artifact for that build commit, checks:
- FDT magic and exact byte-for-byte match between appended and standalone DTB;
- exactly one expected display-panel node and touchscreen node;
- expected panel model, enabled node state, and touchscreen I2C address;
- AnyKernel3 core and recovery update-binary presence;
- installer shell syntax, boot partition target, no vbmeta patch, and both dump/write calls;
- ZIP integrity and payload identity.

The two ZIPs are published together as the Actions artifact:
`SynThink-6.18.70-beryllium-NVT-FTS-flashable-zips`.

## Validation boundary and safety

These are recovery flash packages, not proof that the phone has booted. CI package checks cannot simulate the POCO F1 bootloader, display initialization, Android init, bootanimation, or HOME. No physical boot success is claimed.

The separate DTB identity audit remains `REVIEW_BYTE_ORDER` because the provenance/encoding of the saved device diagnostic values is incomplete. Package-level validation does not resolve that bootloader identity question. Do not treat the package artifact as proof of successful boot or as confirmation that the bootloader will select the DTB as expected. If the recovery cannot resolve the expected boot by-name link, the installer must abort rather than guessing a partition.


## Current packaging implementation (2026-12-23)

- Added `.github/workflows/beryllium-recovery-zips.yml` on `main`.
- It runs after a successful LLVM build on `main`, or manually with a successful LLVM build run ID.
- It produces two distinct ZIP files: `SynThink-6.18.70-beryllium-NVT.zip` and `SynThink-6.18.70-beryllium-FTS.zip`.
- The NVT package uses the Tianma DTB; the FTS package uses the EBBG DTB. The workflow checks that the payload ends with the exact corresponding compiled DTB bytes.
- ZIPs are published together in Actions artifact `SynThink-6.18.70-beryllium-NVT-FTS-flashable-zips` after archive and installer checks.
- The FTS DTB declares `focaltech,ft8719`, but this Linux 6.18 tree still lacks the FT8719 touchscreen driver. Therefore the FTS ZIP is a packaging candidate only; it is NOT a usable FTS touchscreen release until that driver is ported, enabled, and built. Do not flash it expecting touch input.
- The NVT driver is enabled in the 6.18 configuration, but hardware boot/touch remain untested.
- The DTB identity byte-order audit is still review-only. Package generation does not prove bootloader DTB selection or AVB compatibility.
- No successful ZIP artifact is claimed until the workflow actually completes and publishes it.
