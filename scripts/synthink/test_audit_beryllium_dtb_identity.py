#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
import json
import tempfile
import unittest
from pathlib import Path

from audit_beryllium_dtb_identity import (
    IdentityError, byte_swap_identity, compare_identities, load_manifest_identity,
)


class BerylliumDtbIdentityTests(unittest.TestCase):
    def test_matching_stock_and_candidate_ids_pass(self):
        ids = {"qcom,board-id": ["1157627904", "0"],
               "qcom,msm-id": ["1090584576", "16777728"]}
        self.assertEqual(compare_identities(ids, ids), [])

    def test_upstream_encoded_ids_are_not_assumed_equivalent(self):
        stock = {"qcom,board-id": ["1157627904", "0"],
                 "qcom,msm-id": ["1090584576", "16777728"]}
        upstream = {"qcom,board-id": ["69", "0"],
                    "qcom,msm-id": ["321", "131073"]}
        errors = compare_identities(stock, upstream)
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("qcom,board-id" in item for item in errors))
        self.assertTrue(any("qcom,msm-id" in item for item in errors))

    def test_both_panel_variants_reject_unmatched_upstream_ids(self):
        stock = {"qcom,board-id": ["1157627904", "0"],
                 "qcom,msm-id": ["1090584576", "16777728"]}
        # EBBG and Tianma share the same Beryllium common DTS identity.
        compiled = {"qcom,board-id": ["69", "0"],
                    "qcom,msm-id": ["321", "131073"]}
        for variant in ("EBBG", "Tianma"):
            with self.subTest(variant=variant):
                self.assertEqual(len(compare_identities(stock, compiled)), 2)

    def test_byte_swapped_device_diagnostics_match_upstream_cells(self):
        # Device values (0x45000000 / 0x41010000 / 0x01000200) are exactly
        # the 32-bit byte-swapped form of upstream FDT cells (0x45 / 0x141 /
        # 0x20001). This is a diagnostic hint, not a release-pass condition.
        recorded = {
            "qcom,board-id": ["1157627904", "0"],
            "qcom,msm-id": ["1090584576", "16777728"],
        }
        compiled = {
            "qcom,board-id": ["69", "0"],
            "qcom,msm-id": ["321", "131073"],
        }
        self.assertEqual(compare_identities(byte_swap_identity(recorded), compiled), [])

    def test_manifest_preserves_raw_device_diagnostic_ids(self):
        manifest = {
            "device": {
                "observed_dtb_identity": {
                    "qcom,board-id": [1157627904, 0],
                    "qcom,msm-id": [1090584576, 16777728],
                    "evidence_note": "recorded device diagnostics",
                }
            }
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            identity, source = load_manifest_identity(path)
        self.assertEqual(source, "recorded-device-diagnostics")
        self.assertEqual(identity["qcom,board-id"], ["1157627904", "0"])
        self.assertEqual(identity["qcom,msm-id"], ["1090584576", "16777728"])

    def test_manifest_missing_one_root_id_is_rejected(self):
        manifest = {"device": {"observed_dtb_identity": {
            "qcom,board-id": [1157627904, 0]
        }}}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(IdentityError):
                load_manifest_identity(path)

    def test_missing_identity_property_is_rejected(self):
        stock = {"qcom,board-id": ["1", "0"]}
        candidate = {"qcom,board-id": ["1", "0"], "qcom,msm-id": ["2", "3"]}
        self.assertTrue(any("qcom,msm-id" in item for item in compare_identities(stock, candidate)))


if __name__ == "__main__":
    unittest.main()
