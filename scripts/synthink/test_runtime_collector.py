#!/usr/bin/env python3
"""Fixture-driven tests for the Android runtime evidence collector."""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("collect_runtime_evidence.sh")


def shim(directory: Path, name: str, body: str) -> None:
    path = directory / name
    path.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
    path.chmod(0o755)


class RuntimeCollectorTests(unittest.TestCase):
    def test_collects_cmdline_gpu_ownership_and_android_home_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fakebin = root / "fakebin"
            fakebin.mkdir()
            shim(fakebin, "id", 'echo 0')
            shim(fakebin, "getprop", """
case "$1" in
  ro.product.device|ro.build.product) echo beryllium ;;
  sys.boot_completed) echo 1 ;;
  init.svc.surfaceflinger) echo running ;;
  init.svc.bootanim) echo stopped ;;
esac
""")
            shim(fakebin, "uname", 'echo "Linux localhost 6.18.70-SynThink aarch64 GNU/Linux"')
            shim(fakebin, "dumpsys", """
case "$1" in
  activity) echo "mResumedActivity: ActivityRecord{abc u0 com.example.home/.HomeActivity t1}" ;;
  SurfaceFlinger) echo "Display 0: name=Built-in Screen, state=ON" ;;
esac
""")
            shim(fakebin, "cmd", 'echo "com.example.home/.HomeActivity"')
            shim(fakebin, "logcat", 'echo "I BootAnimation: boot animation finished"')
            shim(fakebin, "dmesg", 'echo "[1.0] Linux version 6.18.70"')
            shim(fakebin, "cat", """
case "$1" in
  /proc/cmdline) echo "console=ttyMSM0 msm.skip_gpu=1" ;;
  /proc/bus/input/devices) echo "NVTCapacitiveTouchScreen ABS_MT_POSITION_X" ;;
  *) /bin/cat "$@" ;;
esac
""")

            dev = root / "dev"
            (dev / "dri").mkdir(parents=True)
            (dev / "kgsl-3d0").write_text("")
            (dev / "dri/card0").write_text("")
            sysfs = root / "sys/class/kgsl/kgsl-3d0"
            sysfs.mkdir(parents=True)
            backlight = root / "sys/class/backlight/pmi8998-wled"
            backlight.mkdir(parents=True)
            (backlight / "brightness").write_text("2048\\n")
            (backlight / "actual_brightness").write_text("2048\\n")
            (backlight / "max_brightness").write_text("4095\\n")
            (backlight / "bl_power").write_text("0\\n")

            connector = root / "sys/class/drm/card0-DSI-1"
            connector.mkdir(parents=True)
            (connector / "status").write_text("connected\n", encoding="utf-8")
            (connector / "modes").write_text("1080x2246\n", encoding="utf-8")
            platform_devices = root / "sys/bus/platform/devices"
            platform_devices.mkdir(parents=True)
            drivers = root / "sys/bus/platform/drivers/kgsl-3d0"
            drivers.mkdir(parents=True)
            platform_device = platform_devices / "5000000.qcom,kgsl-3d0"
            platform_device.mkdir()
            (platform_device / "driver").symlink_to(drivers)

            vendor = root / "vendor"
            hw = vendor / "lib64/hw"
            hw.mkdir(parents=True)
            (hw / "hwcomposer.sdm845.so").write_bytes(
                b"\\x00/dev/dri/card0\\x00DRM_IOCTL_MSM_GEM_NEW\\x00/dev/kgsl-3d0\\x00"
            )
            firmware = vendor / "firmware"
            firmware.mkdir(parents=True)
            (firmware / "a630_zap.mdt").write_bytes(b"test")

            cmdline = root / "proc-cmdline"
            cmdline.write_text("console=ttyMSM0 msm.skip_gpu=1\n", encoding="utf-8")

            output = root / "capture"
            env = os.environ.copy()
            env.update({
                "PATH": f"{fakebin}:/usr/bin:/bin",
                "PROC_CMDLINE": str(cmdline),
                "KGSL_DEVICE_NODE": str(dev / "kgsl-3d0"),
                "KGSL_SYSFS_DEVICE": str(sysfs),
                "DRM_CARD0": str(dev / "dri/card0"),
                "PLATFORM_DEVICES": str(platform_devices),
                "DEV_ROOT": str(dev),
                "SYS_ROOT": str(root / "sys"),
                "VENDOR_ROOT": str(vendor),
            })
            result = subprocess.run(
                ["/bin/sh", str(SCRIPT), str(output)],
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=20,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual(
                sorted(p.name for p in output.iterdir() if p.is_file()),
                sorted([
                    "getprop.txt", "uname.txt", "activity.txt", "home-resolver.txt",
                    "surfaceflinger.txt", "display-stack.txt", "drm-connectors.txt", "backlight.txt", "logcat.txt", "dmesg.txt", "input-devices.txt",
                    "kernel-cmdline.txt", "gpu.txt",
                ]),
            )
            self.assertIn("msm.skip_gpu=1", (output / "kernel-cmdline.txt").read_text())
            self.assertIn("backlight_device=pmi8998-wled", (output / "backlight.txt").read_text())
            self.assertIn("brightness=2048", (output / "backlight.txt").read_text())
            display = (output / "display-stack.txt").read_text()
            self.assertIn("hwcomposer.sdm845.so", display)
            self.assertIn("DRM_IOCTL_MSM_GEM_NEW", display)
            self.assertIn("a630_zap.mdt", display)
            self.assertEqual(
                (output / "gpu.txt").read_text(),
                "kgsl_device_node=present\n"
                "kgsl_sysfs_device=present\n"
                "kgsl_bound_driver=kgsl-3d0\n"
                "drm_card0=present\n",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
