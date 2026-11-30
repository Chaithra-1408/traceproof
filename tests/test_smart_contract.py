import unittest
from smart_contract import EvidenceSmartContract, SmartContractResult


class TestEvidenceSmartContract(unittest.TestCase):
    def test_valid_registration(self):
        result = EvidenceSmartContract.evaluate_registration(
            submitter_role="Forensic Investigator",
            submitter_name="Det. Marcus Vance",
            file_hash="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            title="Seized Laptop Hard Drive Image",
            existing_hashes=[]
        )
        self.assertTrue(result.accepted)
        self.assertEqual(result.rule_id, "RULE_REG_ACCEPT")

    def test_unauthorized_submitter_role(self):
        # Court cannot register new physical evidence directly
        result = EvidenceSmartContract.evaluate_registration(
            submitter_role="Court / Evidence Verifier",
            submitter_name="Judge Harrison",
            file_hash="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            title="Unauthorized Submission",
            existing_hashes=[]
        )
        self.assertFalse(result.accepted)
        self.assertEqual(result.rule_id, "RULE_REG_01_ROLE_AUTH")

    def test_duplicate_hash_rejection(self):
        existing_hash = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        result = EvidenceSmartContract.evaluate_registration(
            submitter_role="Police Officer",
            submitter_name="Officer Miller",
            file_hash=existing_hash,
            title="Duplicate submission",
            existing_hashes=[existing_hash]
        )
        self.assertFalse(result.accepted)
        self.assertEqual(result.rule_id, "RULE_REG_03_DUPLICATE_CHECK")

    def test_custody_transfer_authorized_pathway(self):
        evidence = {
            "evidence_id": "EV-001",
            "file_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            "current_custodian": "Officer John Miller",
            "current_custodian_role": "Police Officer"
        }
        # Police -> Forensic Investigator is allowed
        result = EvidenceSmartContract.evaluate_custody_transfer(
            evidence=evidence,
            sender_role="Police Officer",
            sender_name="Officer John Miller",
            receiver_role="Forensic Investigator",
            receiver_name="Det. Marcus Vance",
            presented_file_hash=evidence["file_hash"],
            transfer_reason="Handover for digital forensic triage."
        )
        self.assertTrue(result.accepted)

    def test_custody_transfer_unauthorized_sender(self):
        evidence = {
            "evidence_id": "EV-001",
            "file_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            "current_custodian": "Officer John Miller",
            "current_custodian_role": "Police Officer"
        }
        # Citizen tries to transfer evidence currently possessed by Police
        result = EvidenceSmartContract.evaluate_custody_transfer(
            evidence=evidence,
            sender_role="Citizen / Evidence Submitter",
            sender_name="Alice Wright",
            receiver_role="Court / Evidence Verifier",
            receiver_name="Judge Harrison",
            presented_file_hash=evidence["file_hash"],
            transfer_reason="Attempted unauthorized direct transfer."
        )
        self.assertFalse(result.accepted)
        self.assertEqual(result.rule_id, "RULE_CUST_01_UNAUTHORIZED_SENDER")

    def test_custody_transfer_hash_mismatch(self):
        evidence = {
            "evidence_id": "EV-001",
            "file_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            "current_custodian": "Officer John Miller",
            "current_custodian_role": "Police Officer"
        }
        # Tampered hash presented
        result = EvidenceSmartContract.evaluate_custody_transfer(
            evidence=evidence,
            sender_role="Police Officer",
            sender_name="Officer John Miller",
            receiver_role="Forensic Investigator",
            receiver_name="Det. Marcus Vance",
            presented_file_hash="1111111111111111111111111111111111111111111111111111111111111111",
            transfer_reason="Transfer corrupted item."
        )
        self.assertFalse(result.accepted)
        self.assertEqual(result.rule_id, "RULE_CUST_05_HASH_MISMATCH")


if __name__ == "__main__":
    unittest.main()
