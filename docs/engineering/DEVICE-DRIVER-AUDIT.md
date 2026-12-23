# POCO F1 device-driver audit — Linux 6.18.70

Audit date: 2026-12-23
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


## Compiled DTB touch-node validation (2026-12-23)

The EBBG variant declares a FocalTech FT8719 touchscreen at I2C address 0x38 with compatible `focaltech,ft8719`. The Tianma variant declares a Novatek NT36672A touchscreen at I2C address 0x01 with compatible `novatek,nt36672a-ts`. Both DTS nodes specify 1080x2246 dimensions, GPIO31 interrupt, GPIO32 reset, and default/sleep pinctrl states.

The CI workflow was extended to inspect the compiled DTBs and assert:
- each expected touchscreen compatible node exists and has `status = "okay"`;
- EBBG and Tianma I2C addresses are respectively 0x38 and 0x01;
- both touch nodes report 1080x2246 dimensions and both pinctrl states.

Workflow change: `ee2c72f63988eba5ce4f3a5f8d623e987d3acf1e`. The new checks are pending the next workflow run; source DTS and driver match tables were independently inspected. A successful DTB assertion still does not prove I2C probing, interrupt behavior, panel pairing, touch calibration, or gesture wake on hardware.


## Expanded compiled-DTB wiring checks (2026-12-23)

- [x] Source audit reconfirmed the EBBG panel and FocalTech FT8719 match table, and the Tianma panel and Novatek NT36672A match table. Both touchscreen drivers are built-in in the device config fragment.
- [x] Added `scripts/synthink/check_beryllium_dtb.py` to validate both compiled DTBs after `make Image.gz dtbs`.
- [x] The validator checks the Beryllium board-id/MSM-id, enabled panel node, panel regulator/backlight/reset properties, touchscreen compatible, I2C bus enabled state and address (EBBG 0x38, Tianma 0x01), IRQ/reset, touch regulator supplies, default/sleep pinctrl, 1080x2246 geometry, and that the touchscreen's `panel` phandle points to the exact panel node.
- [x] CI workflow invokes the validator after the existing root-compatible and panel-compatible checks.
- [ ] CI #96 (run `51210923188`) must complete the full build and execute the new validator; earlier runs #93-#95 were cancelled during rapid checker/workflow corrections and are not evidence.
- [ ] This remains structural DTB validation. It does not validate panel command sequencing, I2C controller electrical behavior, touch firmware/IRQ operation, screen-on, calibration, suspend wake or DTBO selection on the phone.
- [ ] The observed legacy Tianma runtime mode reported by the user (147160) still differs from the in-tree driver clock (161331 kHz). Do not alter timings based only on this discrepancy; reconcile against the actual bootloader-selected DTB/DTBO and runtime DRM mode before changing the mode.

## Novatek touchscreen resume/start ordering correction (2026-12-23)

- [x] Source audit found `nvt_ts_start()` enabled the IRQ before releasing the controller from reset. That ordering could expose a stale/invalid interrupt while the touchscreen was still held in reset.
- [x] Changed the start sequence to enable the regulators, release reset, wait 100 ms (matching the controller startup delay already used during probe), then enable the IRQ.
- [x] Kept shutdown ordering as IRQ disable, reset assertion, then regulator disable.
- [x] Added `scripts/synthink/check_novatek_touch_sequence.py` and wired it into the LLVM CI workflow to guard both sequences and the `IRQF_NO_AUTOEN`/input open-close callback wiring.
- [x] CI #98 source-check step passed, including the new Novatek ordering regression checker. Full kernel/DTB build and compiled-DTB wiring validator are still pending. Hardware touch, interrupt, suspend/resume and wake testing remain required.
- [ ] This change does not implement double-tap-to-wake. The in-tree NVT driver currently does not provide a verified gesture-wake protocol for this panel/controller; do not claim DT2W support until implemented and tested.


## CI #98 compiled-DTB result and status semantics (2026-12-23)

- [x] CI #98 compiled both panel DTBs and the expanded `check_beryllium_dtb.py` passed for EBBG and Tianma.
- [x] The subsequent workflow-only touchscreen status assertion failed with `FDT_ERR_NOTFOUND` because it assumed every enabled node must carry an explicit `status` property. In Device Tree, an omitted status property means enabled; only explicit non-`okay` values disable a node.
- [x] Workflow corrected in commit `0eaea087631d460163dc0dd4bd6b28944645ddbb` to accept absent status as enabled while still rejecting an explicit disabled value.
- [ ] Await CI rerun for the corrected assertion and remaining DTB checks. CI #98 did not publish an artifact because the validation step exited before manifest/artifact publication.
- [ ] Compiled-DTB structural success is not hardware proof: I2C probe, panel initialization, IRQ behavior, calibration, suspend/resume and DT2W remain untested on the phone.


## CI #99 compiled-DTB validation completed (2026-12-23)

- [x] CI #99 run `51211830423` completed successfully. The corrected status check accepts a missing `status` property (Device Tree default enabled) and rejects explicit disabled values.
- [x] Both compiled EBBG and Tianma DTBs passed `check_beryllium_dtb.py` and the workflow's additional compatible/address/geometry/pinctrl checks.
- [x] Artifact `17611974272` was independently extracted; both DTB SHA-256 values match the build manifest exactly: EBBG `64023a75d52a954ca842f8b98a531aa3d22d44dc5e12790463b3f76df352f488`, Tianma `9acd80e778833499a88f1ee4cade7178b1d00f4dac8bd879992a8217909720f3`.
- [ ] Panel command sequence, DSI link bring-up, touch I2C probe, interrupt behavior, calibration, suspend/resume and wake behavior still require physical-device validation. DT2W remains unimplemented/unverified.
- [ ] The Tianma runtime mode discrepancy (reported 147160 versus source driver clock 161331 kHz) remains open; do not change timings until the actual bootloader-selected DTB/DTBO and runtime DRM mode are reconciled.


## CI #113 final compiled-DTB and configuration confirmation (2026-12-23)

- [x] CI #113 / run `51221947039` completed successfully; both compiled EBBG and Tianma DTBs passed the current structural panel/touch wiring validators.
- [x] Final build configuration and artifact were produced by the same successful run. The BakaSU v1.0.0 built-in Manual Hook options and required display/touch driver selections passed the workflow checks.
- [ ] This does not resolve the reported Tianma runtime mode discrepancy (147160 versus the in-tree 161331 kHz pixel clock); do not alter timing until the bootloader-selected DTB/DTBO and runtime mode are known.
- [ ] Panel DSI initialization, touchscreen I2C probe/IRQ, calibration, suspend/resume and gesture wake remain hardware tests. DT2W is not implemented/verified.
