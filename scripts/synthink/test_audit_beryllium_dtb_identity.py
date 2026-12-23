#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
import json
import tempfile
import unittest
from pathlib import Path

from audit_beryllium_dtb_identity import (
    IdentityError, compare_identities, load_upstream_identity,
)


class BerylliumDtbIdentityTests(unittest.TestCase):
    def setUp(self):
        self.upstream = {
            "qcom,board-id": ["69", "0"],
            "qcom,msm-id": ["321", "131073"],
        }

    def test_exact_upstream_v618_identity_passes(self):
        self.assertEqual(compare_identities(self.upstream, self.upstream), [])

    def test_byte_swapped_legacy_diagnostics_are_not_the_reference(self):
        # These values came from an old diagnostic capture with unknown output
        # encoding. They are deliberately not used as the authoritative source.
        legacy = {
            "qcom,board-id": ["1157627904", "0"],
            "qcom,msm-id": ["1090584576", "16777728"],
        }
        self.assertEqual(len(compare_identities(self.upstream, legacy)), 2)

    def test_candidate_mismatch_is_rejected(self):
        wrong = {
            "qcom,board-id": ["70", "0"],
            "qcom,msm-id": ["321", "131073"],
        }
        self.assertEqual(len(compare_identities(self.upstream, wrong)), 1)

    def test_manifest_loads_provenance_pinned_upstream_reference(self):
        manifest = {
            "upstream_dtb_identity": {
                "qcom,board-id": [69, 0],
                "qcom,msm-id": [321, 131073],
                "source_repository": "https://github.com/torvalds/linux",
                "source_ref": "v6.18",
                "common_dtsi_path": "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi",
                "common_dtsi_last_commit": "285fee8c65efd7969f9376ed9798afece9a0ccc9",
                "tianma_dts_path": "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-tianma.dts",
                "tianma_touchscreen_commit": "2be670d00b4002f56b11a57a510540001ef1cacb",
                "common_touchscreen_commit": "424246ed3e5d1d7b4a33e2b13a30c8d1b284fad5",
            }
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            identity, provenance = load_upstream_identity(path)
        self.assertEqual(identity, self.upstream)
        self.assertEqual(provenance["source_ref"], "v6.18")
        self.assertEqual(provenance["common_touchscreen_commit"],
                         "424246ed3e5d1d7b4a33e2b13a30c8d1b284fad5")

    def test_missing_upstream_property_is_rejected(self):
        manifest = {"upstream_dtb_identity": {
            "qcom,board-id": [69, 0],
            "source_repository": "https://github.com/torvalds/linux",
            "source_ref": "v6.18",
        }}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(IdentityError):
                load_upstream_identity(path)

    def test_missing_candidate_property_is_rejected(self):
        candidate = {"qcom,board-id": ["69", "0"]}
        self.assertTrue(any("qcom,msm-id" in item
                            for item in compare_identities(self.upstream, candidate)))


if __name__ == "__main__":
    unittest.main()
