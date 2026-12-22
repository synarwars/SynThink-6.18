# POCO F1 device-driver audit — Linux 6.18.70

Audit date: 2026-12-22
Target: Xiaomi POCO F1 / beryllium / SDM845

## Display paths

| Device-tree variant | Compatible | Upstream driver | Config selection |
|---|---|---|---|
| EBBG | `ebbg,ft8719` | `drivers/gpu/drm/panel/panel-ebbg-ft8719.c` | `CONFIG_DRM_PANEL_EBBG_FT8719=y` |
| Tianma | `tianma,fhd-video`, `novatek,nt36672a` | `drivers/gpu/drm/panel/panel-novatek-nt36672a.c` | `CONFIG_DRM_PANEL_NOVATEK_NT36672A=y` |

The MSM DRM/DPU/DSI path is selected built-in with `CONFIG_DRM_MSM=y`. The SDM845 DSI PHY selection is handled by the MSM DRM Kconfig defaults and must be confirmed in the generated final `.config`.

## Touch paths

| Device-tree variant | Compatible | Upstream driver | Config selection |
|---|---|---|---|
| EBBG / FocalTech | `focaltech,ft8719` | `drivers/input/touchscreen/edt-ft5x06.c` | `CONFIG_TOUCHSCREEN_EDT_FT5X06=y` |
| Tianma / Novatek | `novatek,nt36672a-ts` | `drivers/input/touchscreen/novatek-nvt-ts.c` | `CONFIG_TOUCHSCREEN_NOVATEK_NVT_TS=y` |

The EDT FT5x06 driver explicitly matches `focaltech,ft8719` and includes FT8719 chip data. The Novatek NVT driver explicitly matches `novatek,nt36672a-ts` and includes NT36672A chip data. No additional third-party touchscreen driver import is required for these two DT compatibles in this source baseline.

## Common DTS resources already enabled

The common beryllium DTS includes:
- `&gpi_dma1` enabled.
- `&qupv3_id_1` enabled.
- GPIO31 interrupt and GPIO32 reset pinctrl states for touchscreen.
- Shared 1.8 V I/O and panel supply wiring.

These are source-level checks only; actual bus probing, panel sequencing and gesture wake behavior remain runtime tests.

## Config/build status

The following were added to `arch/arm64/configs/synthink_beryllium.config`:
- `CONFIG_DRM=y` (required parent; upstream ARM64 defconfig had DRM=m)
- `CONFIG_BACKLIGHT_CLASS_DEVICE=y` (required by both panel drivers)
- `CONFIG_DRM_MSM=y`
- `CONFIG_DRM_PANEL_EBBG_FT8719=y`
- `CONFIG_DRM_PANEL_NOVATEK_NT36672A=y`
- `CONFIG_TOUCHSCREEN_EDT_FT5X06=y`
- `CONFIG_TOUCHSCREEN_NOVATEK_NVT_TS=y`

The LLVM workflow now asserts these final merged config values and checks that SUSFS and Tracepoint Hook remain disabled. Run #23 exposed that `CONFIG_DRM_MSM=y` cannot be retained while parent `CONFIG_DRM=m`; Kconfig limits the child to module. The config now promotes DRM and the panel backlight framework to built-in. Run #25 validates the corrected dependency set:
https://github.com/synarwars/SynThink-6.18/actions/runs/51016704093

## Not yet validated

- The final merged `.config` actually retains every requested built-in option after `olddefconfig`.
- Both DTBs compile with the panel/touch nodes and all referenced labels.
- The complete BakaSU-enabled `Image.gz` build passes.
- EBBG and Tianma panels initialize on the device.
- FocalTech and Novatek touch input works on the respective panel variants.
- DT2W/gesture wake works through suspend/resume on both variants.

Do not treat a matching driver table entry or successful compile as proof of working touch hardware. Test the two panel/touch combinations independently.
