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
        "drm-connectors.txt": "connector=card0-DSI-1\nstatus=connected\nmode=1080x2246\n",
        "backlight.txt": "backlight_device=pmi8998-wled\nbrightness=2048\nactual_brightness=2048\nmax_brightness=4095\nbl_power=0\n",
        "display-stack.txt": "hwcomposer.sdm845.so gralloc.sdm845.so /dev/dri/card0\n",
        "logcat.txt": "I BootAnimation: boot animation finished\n",
        "dmesg.txt": "[ 1.0] Linux version 6.18.70\n",
        "input-devices.txt": "NVTCapacitiveTouchScreen\n  ABS_MT_POSITION_X\n",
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

    def test_boot_to_home_does_not_require_kgsl_or_gpu_skip_workaround(self):
        data = fixture()
        data.pop("gpu.txt", None)
        data.pop("kernel-cmdline.txt", None)
        report = MODULE.verify_runtime_evidence(data)
        self.assertEqual(report["result"], "PASS")
        self.assertTrue(any("KGSL/vendor GPU" in item for item in report["limitations"]))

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

    def test_accepts_aosp_bootanimation_done_log(self):
        data = fixture()
        data["logcat.txt"] = "I BootAnimation: BootAnimation start\\nI BootAnimation: BootAnimation done\\n"
        report = MODULE.verify_runtime_evidence(data)
        self.assertTrue(report["checks"]["bootanimation_observed_and_stopped"])

    def test_rejects_bootanimation_without_completion_evidence(self):
        data = fixture()
        data["logcat.txt"] = "I BootAnimation: start animation\\n"
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "does not prove BootAnimation completed"):
            MODULE.verify_runtime_evidence(data)

    def test_rejects_missing_vendor_display_hal(self):
        data = fixture()
        data["display-stack.txt"] = "gralloc.sdm845.so only\\n"
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "display HAL/composer"):
            MODULE.verify_runtime_evidence(data)

    def test_rejects_missing_vendor_gralloc(self):
        data = fixture()
        data["display-stack.txt"] = "hwcomposer.sdm845.so only\\n"
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "display allocator/gralloc"):
            MODULE.verify_runtime_evidence(data)

    def test_rejects_panel_backlight_off(self):
        data = fixture()
        data["backlight.txt"] = "backlight_device=pmi8998-wled\nbrightness=0\nactual_brightness=0\nmax_brightness=4095\nbl_power=0\n"
        with self.assertRaisesRegex(MODULE.RuntimeEvidenceError, "no active panel backlight"):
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
