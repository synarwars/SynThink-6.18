#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Guard the Linux 6.18 page-pool PFN iteration compatibility port."""

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "drivers/gpu/msm/kgsl_pool.c"


class KgslPoolLinux618Tests(unittest.TestCase):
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
