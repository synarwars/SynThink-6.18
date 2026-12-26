#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Guard the Linux 6.18 page-pool PFN iteration compatibility port."""

from pathlib import Path
import importlib.util
import unittest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "drivers/gpu/msm/kgsl_pool.c"
_spec = importlib.util.spec_from_file_location(
    "prepare_kgsl_in_tree", ROOT / "scripts/synthink/prepare_kgsl_in_tree.py"
)
_prepare = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_prepare)


class KgslPoolLinux618Tests(unittest.TestCase):
    def test_no_removed_linux_618_apis_remain_anywhere_in_kgsl(self):
        self.assertEqual(_prepare.find_legacy_api_uses(), [])

    def test_midframe_timer_includes_linux_hrtimer_header(self):
        source = (ROOT / "drivers/gpu/msm/kgsl_pwrscale.c").read_text()
        self.assertIn("#include <linux/hrtimer.h>", source)

    def test_compound_page_iteration_uses_pfn_helpers(self):
        source = SOURCE.read_text(encoding="utf-8")
        self.assertNotIn("nth_page(", source)
        self.assertIn("pfn_to_page(page_to_pfn(p) + i)", source)
        self.assertIn("pfn_to_page(page_to_pfn(p) + count)", source)
        self.assertIn("pfn_to_page(page_to_pfn(page) + j)", source)

    def test_shrinker_uses_linux_618_lifecycle(self):
        source = SOURCE.read_text(encoding="utf-8")
        self.assertIn("shrinker_alloc(0, \"kgsl_pool\")", source)
        self.assertIn("shrinker_register(kgsl_pool_shrinker)", source)
        self.assertIn("shrinker_free(kgsl_pool_shrinker)", source)
        self.assertNotIn("register_shrinker(", source)
        self.assertNotIn("unregister_shrinker(", source)


if __name__ == "__main__":
    unittest.main()
