#!/usr/bin/env python3
import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("verify_runtime_acceptance.py")
SPEC = importlib.util.spec_from_file_location("runtime_acceptance", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def fixture():
    return {
        "getprop.txt": (
            "[ro.product.device]: [beryllium]\n"
            "[sys.boot_completed]: [1]\n"
            "[init.svc.surfaceflinger]: [running]\n"
            "[init.svc.bootanim]: [stopped]\n"
        ),
        "uname.txt": "Linux localhost 6.18.70-SynThink #1 SMP PREEMPT aarch64 GNU/Linux\n",
        "activity.txt": "mResumedActivity: ActivityRecord{abc u0 com.example.home/.HomeActivity t1}\n",
        "home-resolver.txt": "com.example.home/.HomeActivity\n",
        "surfaceflinger.txt": "Display 0: name=Built-in Screen, state=ON\n",
        "logcat.txt": "I BootAnimation: boot animation finished\n",
        "dmesg.txt": "[ 1.0] Linux version 6.18.70\n",
        "input-devices.txt": "NVTCapacitiveTouchScreen\n  ABS_MT_POSITION_X\n",
        "kernel-cmdline.txt": "console=ttyMSM0 msm.skip_gpu=1\n",
        "gpu.txt": "kgsl_device_node=present\nkgsl_sysfs_device=present\nkgsl_bound_driver=kgsl-3d0\ndrm_card0=present\n",
    }


class RuntimeAcceptanceTests(unittest.TestCase):

    def test_android_getprop_bracket_format_is_parsed(self):
        self.assertEqual(
            MODULE.prop("[sys.boot_completed]: [1]\n", "sys.boot_completed"),
            "1",
        )

    def test_accepts_complete_boot_to_home_evidence(self):
        report = MODULE.verify_runtime_evidence(fixture())
        self.assertEqual(report["result"], "PASS")
        self.assertEqual(report["checks"]["resumed_home_component"],
                         "com.example.home/.HomeActivity")

    def test_rejects_missing_or_wrong_gpu_skip_parameter(self):
        data = fixture()
        data["kernel-cmdline.txt"] = "console=ttyMSM0 msm.skip_gpu=0\n"
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "exactly one msm.skip_gpu=1"):
            MODULE.verify_runtime_evidence(data)

    def test_rejects_duplicate_gpu_skip_parameter(self):
        data = fixture()
        data["kernel-cmdline.txt"] += "msm.skip_gpu=1\n"
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "exactly one msm.skip_gpu=1"):
            MODULE.verify_runtime_evidence(data)

    def test_rejects_unbound_kgsl_driver(self):
        data = fixture()
        data["gpu.txt"] = data["gpu.txt"].replace("kgsl_bound_driver=kgsl-3d0", "kgsl_bound_driver=unbound")
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "bound KGSL platform driver"):
            MODULE.verify_runtime_evidence(data)

    def test_rejects_missing_kgsl_device_node(self):
        data = fixture()
        data["gpu.txt"] = data["gpu.txt"].replace("kgsl_device_node=present\n", "")
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "/dev/kgsl-3d0"):
            MODULE.verify_runtime_evidence(data)

    def test_rejects_wrong_device(self):
        data = fixture()
        data["getprop.txt"] = data["getprop.txt"].replace("[beryllium]", "[generic]", 1)
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "device must identify as beryllium"):
            MODULE.verify_runtime_evidence(data)

    def test_rejects_wrong_kernel_release(self):
        data = fixture()
        data["uname.txt"] = "Linux localhost 4.9.337-Chimera-V4 aarch64 GNU/Linux\\n"
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "running kernel must be 6.18.70"):
            MODULE.verify_runtime_evidence(data)

    def test_rejects_boot_not_completed(self):
        data = fixture()
        data["getprop.txt"] = data["getprop.txt"].replace("[1]", "[0]", 1)
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "sys.boot_completed"):
            MODULE.verify_runtime_evidence(data)

    def test_rejects_home_not_foreground(self):
        data = fixture()
        data["activity.txt"] = "mResumedActivity: ActivityRecord{abc u0 com.android.settings/.Settings t1}\n"
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "does not match resolved HOME"):
            MODULE.verify_runtime_evidence(data)

    def test_rejects_bootanimation_without_completion_evidence(self):
        data = fixture()
        data["logcat.txt"] = "I BootAnimation: start animation\\n"
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "does not prove BootAnimation completed"):
            MODULE.verify_runtime_evidence(data)

    def test_rejects_display_not_active(self):
        data = fixture()
        data["surfaceflinger.txt"] = "Display 0: name=Built-in Screen, state=OFF\\n"
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "not proven active"):
            MODULE.verify_runtime_evidence(data)

    def test_rejects_missing_bootanimation_log(self):
        data = fixture()
        data["logcat.txt"] = "SurfaceFlinger started\n"
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "BootAnimation"):
            MODULE.verify_runtime_evidence(data)

    def test_rejects_fatal_kernel_diagnostic(self):
        data = fixture()
        data["dmesg.txt"] += "Kernel panic - not syncing: test\n"
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "fatal kernel"):
            MODULE.verify_runtime_evidence(data)

    def test_rejects_missing_touchscreen(self):
        data = fixture()
        data["input-devices.txt"] = "gpio-keys\n"
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "touchscreen"):
            MODULE.verify_runtime_evidence(data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
