import copy
import json
import unittest
from pathlib import Path

from scripts.synthink.verify_stock_evidence_manifest import ManifestError, validate_manifest


MANIFEST = Path(__file__).resolve().parents[2] / "device-evidence" / "stock-boot-chain-manifest.json"


class StockEvidenceManifestTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(MANIFEST.read_text(encoding="utf-8"))

    def test_current_manifest_is_well_formed_but_not_flash_ready(self):
        report = validate_manifest(self.data)
        self.assertEqual(report["manifest_schema"], "PASS")
        self.assertEqual(report["boot_chain_readiness"], "BLOCKED")
        self.assertFalse(report["flash_approved"])
        self.assertTrue(any("DTBO" in item for item in report["blockers"]))
        self.assertTrue(any("bootanimation" in item for item in report["blockers"]))
        self.assertTrue(any("launcher/home" in item for item in report["blockers"]))


    def test_boot_and_vbmeta_only_package_does_not_require_separate_dtbo(self):
        data = copy.deepcopy(self.data)
        data["partitions"].pop("dtbo", None)
        data["images"].pop("dtbo", None)
        report = validate_manifest(data)
        self.assertEqual(report["manifest_schema"], "PASS")
        self.assertEqual(report["dtbo_metadata"], "NOT_REQUIRED_AS_SEPARATE_ROM_IMAGE")
        self.assertFalse(report["flash_approved"])
        self.assertTrue(any("AVB" in item for item in report["blockers"]))

    def test_rejects_wrong_device(self):
        bad = copy.deepcopy(self.data)
        bad["device"]["codename"] = "unknown"
        with self.assertRaises(ManifestError):
            validate_manifest(bad)

    def test_rejects_malformed_hash(self):
        bad = copy.deepcopy(self.data)
        bad["images"]["boot"]["sha256"] = "not-a-hash"
        with self.assertRaises(ManifestError):
            validate_manifest(bad)

    def test_rejects_flash_approval_claim_without_all_gates(self):
        bad = copy.deepcopy(self.data)
        bad["evidence_limits"]["flash_approved"] = True
        report = validate_manifest(bad)
        self.assertEqual(report["boot_chain_readiness"], "BLOCKED")
        self.assertFalse(report["flash_approved"])


if __name__ == "__main__":
    unittest.main()
