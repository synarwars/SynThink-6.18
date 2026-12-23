#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
import unittest

from audit_beryllium_dtb_identity import compare_identities


class BerylliumDtbIdentityTests(unittest.TestCase):
    def test_matching_stock_and_candidate_ids_pass(self):
        ids = {"qcom,board-id": ["1157627904", "0"],
               "qcom,msm-id": ["1090584576", "16777728"]}
        self.assertEqual(compare_identities(ids, ids), [])

    def test_different_upstream_encoded_ids_are_not_assumed_equivalent(self):
        stock = {"qcom,board-id": ["1157627904", "0"],
                 "qcom,msm-id": ["1090584576", "16777728"]}
        upstream = {"qcom,board-id": ["69", "0"],
                    "qcom,msm-id": ["321", "131073"]}
        errors = compare_identities(stock, upstream)
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("qcom,board-id" in item for item in errors))
        self.assertTrue(any("qcom,msm-id" in item for item in errors))

    def test_missing_identity_property_is_rejected(self):
        stock = {"qcom,board-id": ["1", "0"]}
        candidate = {"qcom,board-id": ["1", "0"], "qcom,msm-id": ["2", "3"]}
        self.assertTrue(any("qcom,msm-id" in item for item in compare_identities(stock, candidate)))


if __name__ == "__main__":
    unittest.main()
