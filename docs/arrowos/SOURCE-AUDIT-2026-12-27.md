# ArrowOS 13.1 Beryllium source audit — 2026-12-27

## Confirmed device-tree candidate

Repository: https://github.com/resist15/device_xiaomi_beryllium
Branch: `topaz`
Commit: `35207bb269d602aedd9e21b24ea3b8c2b073c45e`

The repository README identifies POCO F1 / Beryllium / SDM845. Its `BoardConfig.mk` and `device.mk` are accessible and show:
- `TARGET_OTA_ASSERT_DEVICE := beryllium`
- ext4 system/vendor/system_ext image definitions
- system_ext as a distinct output image in this device-tree generation
- `TARGET_KERNEL_VERSION := 4.9`
- `TARGET_KERNEL_CONFIG += beryllium_defconfig`
- `TARGET_KERNEL_APPEND_DTB := true`
- `BOARD_BOOT_HEADER_VERSION := 1`
- AVB enabled

This is a useful ArrowOS-era device-tree candidate, but it is **not ready to pair with SynThink 6.18**. In particular, its kernel version/config and generated partition image assumptions must be reconciled before build. The source's separate system_ext image declaration also needs adaptation to this device's actual physical `cust` -> `/system_ext` layout.

## Vendor source audit

Candidate repository: https://github.com/resist15/vendor_xiaomi_beryllium
Only visible branch at audit time: `fourteen` (commit `a41c2938b61dc8a04308db2c7a175ab58aaece9a`).

That branch name indicates Android 14-era content and is not accepted as an Android 13.1 vendor pin without a full blob/API comparison. Do not combine it blindly with the ArrowOS 13.1 device tree.

## Other common source candidates

- `resist15/android_device_qcom_common`: branches `rippa`, `shinka`, `shinka-old`, `shinka-test`; no Android 13.1 branch confirmed.
- `resist15/proprietary_vendor_qcom_common`: branches `rippa`, `rippa_old`, `shinka`, `shinka-old`; no Android 13.1 branch confirmed.

## Decision

Use ArrowOS upstream manifest branch `arrow-13.1` as the ROM framework baseline, and use the 2023 Beryllium ArrowOS Vanilla package as a behavior/reference artifact. Do not yet pin the device/vendor candidates into a build manifest. The Android 13.1 matching device/common/vendor branch set and firmware/blob baseline must be verified first; otherwise CI could build an internally inconsistent ROM/kernel combination that fails at boot.
