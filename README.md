# SynThink 6.18

Clean-room porting workspace for Linux 6.18.y on Xiaomi POCO F1 (beryllium, Qualcomm SDM845).

## Project direction

- Start from an unmodified upstream Linux 6.18.y source baseline.
- Port SDM845/beryllium support deliberately; do not blindly transplant the previous custom-kernel tree.
- Preserve the device's existing physical partition layout and Android boot contract.
- Validate boot, display/DSI, touch (NVT and FTS), DT2W, and recovery before performance tuning.
- Integrate BakaSU only after the base kernel build and device wiring are verified.

## Device baseline

See [docs/DEVICE-BASELINE.md](docs/DEVICE-BASELINE.md) for the command output facts supplied during initial device inspection.

## Source and licensing

The upstream Linux kernel is licensed under GPL-2.0-only with the Linux syscall exception, with additional licenses applying to individual files and components. See [COPYING](COPYING), and retain the upstream `LICENSES/` directory and all per-file SPDX notices when importing the complete source tree.

**Source import status:** this initial repository commit records project documentation and the device baseline. It does not yet contain the complete Linux 6.18.y source tree. The full source import must preserve upstream history/attribution and all license files; do not treat this documentation-only commit as a kernel source import.
