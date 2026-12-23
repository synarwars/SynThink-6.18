# Beryllium recovery ZIPs: NVT and FTS

## Panel/touch mapping

| Recovery ZIP | Display panel DTB | Touch controller node | I2C address | Build payload |
|---|---|---|---:|---|
| NVT | Tianma / Novatek NT36672A | `novatek,nt36672a-ts` | `0x01` | `tianma/Image.gz-dtb` |
| FTS | EBBG / FT8719 | `focaltech,ft8719` | `0x38` | `ebbg/Image.gz-dtb` |

The names refer to the touchscreen controller, not just the display panel. The NVT package must use the Tianma DTB; the FTS package must use the EBBG DTB. The build workflow already validates the panel node, touch node, I2C address, and 1080x2246 dimensions. The packaging workflow repeats the mapping checks and compares the DTB appended to each Image.gz-dtb byte-for-byte with the standalone DTB.

## Installer behavior

Both packages use the upstream osm0sis AnyKernel3 core. The installer:
- accepts only the `beryllium` device identity;
- targets `/dev/block/bootdevice/by-name/boot` with non-A/B slot handling;
- dumps the existing boot image and repacks it with the selected `Image.gz-dtb`;
- keeps the existing ramdisk and its detected compression;
- preserves AVB flags (`PATCH_VBMETA_FLAG=0`);
- does not flash DTBO, vendor_boot, vbmeta, or any other partition.

## Validation boundary

CI checks archive integrity, required AnyKernel3 installer files, shell syntax, boot target, the selected panel/touch DTB, and the embedded DTB bytes. This does not simulate the POCO F1 bootloader or Android init, and does not prove bootanimation or HOME. These are two recovery test candidates, not a claim that either variant has booted successfully. If the current ROM boot partition layout differs from the expected by-name boot link, the installer must abort rather than guessing another partition.


## Known release caveat

The DTB identity audit has reported `REVIEW_BYTE_ORDER` for both variants because the stored device diagnostic encoding provenance is incomplete. The two ZIPs are therefore generated as separate recovery test candidates after package-level validation; this CI does not certify the bootloader's DTB selection semantics or authorize blind flashing. Do not cross-flash NVT/Tianma and FTS/EBBG. The physical panel must match the package.
