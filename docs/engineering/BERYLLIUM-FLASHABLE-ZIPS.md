> **Current status:** The active package contract is exactly two ZIPs (NVT and FTS), each containing one root `Image.gz-dtb` with five appended DTBs. See `MULTI-DTB-NVT-FTS-2026-12-24.md` for current validation and blockers. No package is approved until display/clock handoff and physical boot-to-HOME are verified.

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

Both packages use the pinned osm0sis AnyKernel3 core revision `41f04bdb4ee30a44e429c2c1131d5e8bb32b15f1`. The active installer is `scripts/synthink/anykernel.sh`. Each ZIP:
- identifies the target as `beryllium`;
- targets `/dev/block/bootdevice/by-name/boot` only;
- requires the diagnostic storage path to be available for read-only evidence collectors;
- repacks the existing boot image with the selected `Image.gz-dtb`, retaining the ROM ramdisk and boot metadata;
- adds diagnostic cmdline tokens `msm.skip_gpu=1 drm.debug=0x1ff loglevel=8 ignore_loglevel`;
- writes the boot partition only; it does not directly write vbmeta, dtbo, vendor_boot, system, or vendor partitions.

**Explicit packaging decision:** neither ZIP includes a previous-boot restore utility, a boot snapshot, a rollback command, or a factory-stock boot image. The installer does not create or copy any such file. The user must independently keep a known-good recovery/boot image before flashing. Removing the rollback helper also removes the automated in-package recovery path; do not imply otherwise.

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


## USB-first bring-up (2026-12-23)

### Assessment of the proposal

The USB-first direction is valid: establish the SDM845 USB controller, PHY, gadget and Android FunctionFS path first, then use ADB to collect runtime evidence before attempting broader hardware work. The statement that DTB import is always simple and only needs an API-name adjustment is **not fully valid**. A DTB is a hardware description, not a kernel-independent binary contract. A source DTS can often be ported with limited edits when the target kernel retains compatible bindings, but every compatible string, property, regulator, clock, reset, interrupt, IOMMU, power-domain and PHY reference must match the target driver's binding and the actual board wiring. A syntactically valid DTB can still probe-fail or hang a subsystem.

### USB hardware path already present

The Beryllium common DTS already enables `&usb_1`, sets `&usb_1_dwc3 { dr_mode = "peripheral"; }`, and enables the SDM845 QUSB2 HS PHY and QMP USB3 PHY with their supplies and trim properties. The SDM845 SoC DTS supplies the DWC3 wrapper resources, clocks, interrupts, interconnects, power domain and PHY links. This is a coherent upstream-style starting point; it is not proof that Android's gadget userspace is configured correctly.

### Kernel changes

- Added built-in USB core, gadget/configfs, FunctionFS (ADB), Qualcomm DWC3 glue, QUSB2 and QMP PHY support to `synthink_beryllium.config`.
- Added built-in debugfs, tracing, usbmon, dynamic debug and printk timestamps for runtime diagnosis.
- Extended `check_beryllium_boot_config.py` so the final post-`olddefconfig` configuration fails closed if the essential USB controller/PHY/FunctionFS/debug options are missing.
- Added `scripts/synthink/collect_usb_runtime.sh`, a read-only on-device collector for dmesg, kernel logcat, USB device/gadget/UDC state, USB role, Type-C, PHY and DWC3/usbmon debugfs. The ZIP build checks its shell syntax.

### Android init boundary

The kernel repository does not contain the Arrow ROM's vendor init scripts or SELinux policy. Android init owns configfs gadget composition and the `sys.usb.config` / `sys.usb.state` transitions; the kernel only provides the controller, PHY and gadget functions. We deliberately do not replace the ROM's `init.usb.configfs.rc` or add a competing init service without the matching ROM source and SELinux rules. After Android/ADB starts, run the collector as root:

```sh
su -c 'sh /path/to/collect_usb_runtime.sh /data/local/tmp/synthink-usb-runtime'
```

Then pull `/data/local/tmp/synthink-usb-runtime` over ADB. If ADB never enumerates, this userspace collector cannot run; early failures must then be diagnosed from UART/pstore/recovery logs or a host-side USB capture.

### Remaining validation

- CI must confirm the merged config keeps the USB symbols built-in after `olddefconfig` and that the kernel/DTBs compile.
- Runtime still needs a real cable/host test: UDC registration, ADB FunctionFS bind, host enumeration, disconnect/reconnect and stable dmesg.
- The current DWC3 node is peripheral-only. OTG/host mode should not be enabled until the Beryllium connector/role-detection wiring and Android policy are verified.
- This change does not claim that USB works on hardware, and does not claim that Android init is already integrated.


## Display handoff and rollback correction — 2026-12-24

- DPU resource-manager INTF handles are initialized before display IOMMU attach. For each enabled timing engine, the handoff path proves the raw line counter is advancing, disables timing, then requires five stable 1 ms samples within 100 ms before allowing MMU attach. SDM845 DPU v4 does not use `get_status()` as a frame-completion poll.
- `disp_cc_mdss_mdp_clk_src` now uses `clk_rcg2_shared_no_init_park_ops` with `CLK_IS_CRITICAL`: the initial bootloader-selected rate is not parked to XO at clock registration, and the CCF critical reference holds the RCG/selected parent across `clk_disable_unused()`. This is source-level reasoning; physical PLL/GDSC behavior remains to be tested.
- The restore helper was renamed because it restores the pre-install boot snapshot, not necessarily factory stock. The ZIP includes the helper and prints the recovery command. Installer/restore shell syntax and source contracts are CI-gated.
- Despite source and ZIP validation, the phone's physical boot-to-bootanimation/HOME remains FAILED until the user confirms a successful device test.


## Uploaded ArrowOS package boot-image distinction — 2026-12-24

- The user-provided `arrowos.zip` was inspected from the Library. Its embedded `boot.img` is 67,092,480 bytes, SHA-256 `40aa0fc9aa015793eddc6153b32794bdc88004ea3b2507cfe40971d68c7c8682`, Android boot header v1/page size 4096, kernel component 22,779,258 bytes and ramdisk 1,364,576 bytes.
- The existing `stock-boot-chain-manifest.json` records a different boot image hash (`daeabf584cbb0ee332927d84781feed61e5bb18fa76f607f8eb7272ee56064ff`) and kernel/ramdisk component sizes. These are not interchangeable images.
- Therefore the ZIP's `restore_previous_boot.sh` must restore only the exact live boot partition snapshot captured immediately before SynThink installation. It must not claim to restore the ArrowOS package boot image or factory stock. The separate ArrowOS package boot.img is not embedded in the SynThink ZIP.


## Superseding implementation check — 2026-12-25

- Build #402 failed in the DPU translation unit at the local identifier `current`: the kernel's `current` macro expands to `get_current()`, producing a conflicting function declaration under Clang. The line-counter local is renamed to `line_count_now`; this is a compile fix, not a display runtime pass.
- The display-handoff path remains ordered as DPU RM/INTF discovery, proof that an active line counter advances, timing-engine disable, five stable raw line-count samples, disabled-state confirmation, then display IOMMU attach. SDM845 DPU v4 status is not treated as a frame-drain signal.
- The MDP root clock still uses no-init-park plus a critical CCF reference to preserve its bootloader-selected parent across unused-clock cleanup. Hardware PLL/GDSC behavior remains unverified.
- The visible display path still has separate unverified stages: DSI host, 10nm PHY, Tianma NT36672A or EBBG FT8719 panel reset/bias/DCS/backlight, DRM connector/modeset, KGSL Adreno 630 with GMU/SQE/ZAP firmware, vendor HWC/gralloc, SurfaceFlinger and Android bootanimation/HOME. Runtime evidence is required; CI cannot certify these.
- Per user instruction, the previous-boot snapshot and restore utility are removed. The source helper `scripts/synthink/restore_previous_boot.sh` is deleted; installer no longer creates a boot snapshot, copies a restore helper, or prints a restore command. ZIP packaging and acceptance now fail if any restore/rollback/previous-boot tool appears.
- Two flashable packages remain the only intended outputs: NVT/Tianma and FTS/EBBG. Each must contain one root `Image.gz-dtb` with exactly five appended board DTBs, no standalone `Image.gz`, no `dtbs/` directory, and no loose `.dtb` files.
- Build #402 did not produce an accepted artifact. New compile, both ZIP acceptance checks and ten-DTB identity audit must pass on the same main commit. The user's physical result remains POCO splash then black screen; bootanimation and HOME are not verified and flash approval remains false.


## Current correction — 2026-12-25

- Previous historical sections describing `restore_previous_boot.sh`, a boot snapshot, or a rollback command are superseded by the explicit packaging decision above. The source helper has been deleted; both AnyKernel installers and the ZIP workflow reject restore/rollback/backup entries.
- Build #402 failed while compiling `drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c`: the local identifier `current` expanded to the arm64 `current` macro (`get_current()`), producing `-Wstrict-prototypes` and conflicting-type errors. The DPU code now uses `line_count_now`; the display regression checker was updated to assert that identifier. A fresh build is required to verify this correction.
- The previous boot-to-black-screen failure remains unresolved at hardware level. No bootanimation, HOME, or flash approval is claimed.
