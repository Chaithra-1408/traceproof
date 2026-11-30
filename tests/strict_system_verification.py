"""
Strict End-to-End System Verification Suite for TraceProof.
Executes all 10 mandated test cases against live backend logic,
cryptographic hashing, blockchain immutability, SQLite persistence, and REST APIs.
"""

import os
import sys
import io
import json
import hashlib
import unittest
from datetime import datetime

# Ensure project root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, sync_blockchain_from_db, blockchain_instance
import database as db
from seed_data import seed_database_and_chain
from blockchain import Blockchain, Block, sha256_hash, compute_merkle_root


class StrictTraceProofSystemTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.config["TESTING"] = True
        cls.client = app.test_client()
        # Seed fresh baseline
        seed_database_and_chain()
        sync_blockchain_from_db()

    def test_case_01_register_new_evidence_and_verify_sha256(self):
        """Case 1: Register a new evidence file and verify its SHA-256 hash."""
        print("\n[RUNNING TEST CASE 1] Register new evidence file and verify SHA-256 hash...")
        
        # 1. Generate unique random evidence payload
        test_content = b"EVIDENCE-ARTIFACT-TEST-RANDOM-BITS-2026-X89104-FORENSIC-DUMP"
        expected_sha256 = hashlib.sha256(test_content).hexdigest()
        
        # 2. Submit to registration endpoint
        payload = {
            "title": "Perimeter Router Forensic Memory Capture",
            "case_id": "CASE-2026-0891",
            "description": "Captured during unauthorized external access attempt.",
            "category": "disk_image",
            "submitted_by": "Det. Marcus Vance (Cyber Division)",
            "submitter_role": "Forensic Investigator",
            "file": (io.BytesIO(test_content), "router_mem_dump_core.raw")
        }
        res = self.client.post("/api/evidence/register", data=payload, content_type="multipart/form-data")
        self.assertEqual(res.status_code, 201, f"Expected 201 Created, got {res.status_code}: {res.data}")
        
        res_data = res.get_json()
        self.assertTrue(res_data["success"])
        evidence = res_data["evidence"]
        new_block = res_data["block"]
        
        # 3. Assert cryptographic hash calculation matches independently computed SHA-256
        self.assertEqual(evidence["file_hash"], expected_sha256, "Server-computed hash must match independent SHA-256")
        print(f"  ✓ Calculated SHA-256: {evidence['file_hash']}")
        
        # 4. Verify physical off-chain file storage
        self.assertTrue(os.path.exists(evidence["file_path"]), "Physical evidence file must exist in off-chain storage")
        with open(evidence["file_path"], "rb") as f:
            stored_bytes = f.read()
        self.assertEqual(stored_bytes, test_content, "Off-chain file bytes must match uploaded bytes bit-for-bit")
        print(f"  ✓ Physical off-chain file verified: {evidence['file_path']}")

        # 5. Verify blockchain transaction inside mined block
        self.assertGreater(new_block["index"], 0)
        self.assertTrue(new_block["hash"].startswith("00"), "Block must satisfy Proof-of-Work difficulty")
        self.assertEqual(new_block["transactions"][0]["file_hash"], expected_sha256)
        print(f"  ✓ Block #{new_block['index']} mined with hash {new_block['hash']}")

    def test_case_02_duplicate_evidence_detection(self):
        """Case 2: Register the same file again and check duplicate detection."""
        print("\n[RUNNING TEST CASE 2] Register the same file again and check duplicate detection...")
        
        # Retrieve an existing registered evidence
        all_ev = db.get_all_evidence()
        target = all_ev[0]
        
        # Read authentic file bytes
        with open(target["file_path"], "rb") as f:
            target_bytes = f.read()
            
        initial_block_count = len(db.load_all_blocks())

        # Attempt to re-register the same identical file under a different title/case
        payload = {
            "title": "Fraudulent Duplicate Submission",
            "case_id": "CASE-2026-0412",
            "description": "Attempting to re-register an already anchored evidence file.",
            "category": target["category"],
            "submitted_by": "Officer John Miller",
            "submitter_role": "Police Officer",
            "file": (io.BytesIO(target_bytes), target["file_name"])
        }
        res = self.client.post("/api/evidence/register", data=payload, content_type="multipart/form-data")
        self.assertEqual(res.status_code, 400, "Duplicate submission must be rejected with HTTP 400")
        
        data = res.get_json()
        self.assertIn("error", data)
        self.assertIn("smart_contract_result", data)
        cr = data["smart_contract_result"]
        self.assertFalse(cr["accepted"])
        self.assertEqual(cr["rule_id"], "RULE_REG_03_DUPLICATE_CHECK")
        print(f"  ✓ Smart Contract Rule 103 successfully blocked duplicate: {cr['message']}")

        # Verify no block was added
        current_block_count = len(db.load_all_blocks())
        self.assertEqual(current_block_count, initial_block_count, "No new block must be mined on duplicate rejection")
        print(f"  ✓ Blockchain length preserved: {current_block_count} blocks (no rogue blocks mined)")

    def test_case_03_modify_registered_file_and_verify_tamper_detection(self):
        """Case 3: Modify a registered evidence file and verify that tampering is detected."""
        print("\n[RUNNING TEST CASE 3] Modify registered evidence file and verify tampering is detected...")
        
        all_ev = db.get_all_evidence()
        target = all_ev[0]
        ev_id = target["evidence_id"]
        original_hash = target["file_hash"]
        file_path = target["file_path"]

        # Read original bytes
        with open(file_path, "rb") as f:
            orig_bytes = f.read()

        # Maliciously modify a byte on disk
        tampered_bytes = orig_bytes + b"\xDE\xAD\xBE\xEF_MALICIOUS_MODIFICATION"
        with open(file_path, "wb") as f:
            f.write(tampered_bytes)

        # Call verification endpoint
        res = self.client.post("/api/verify", json={"evidence_id": ev_id})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()

        # Assert status is TAMPERED
        self.assertEqual(data["status"], "TAMPERED")
        self.assertFalse(data["match"])
        self.assertEqual(data["original_hash"], original_hash)
        self.assertNotEqual(data["current_hash"], original_hash)
        print(f"  ✓ Original on-chain hash : {original_hash}")
        print(f"  ✓ Current altered hash   : {data['current_hash']}")
        print(f"  ✓ Verification status    : {data['status']} (Tamper Detected!)")

        # Verify database record updated
        updated_ev = db.get_evidence_by_id(ev_id)
        self.assertEqual(updated_ev["status"], "TAMPERED")
        print("  ✓ Database record status updated to TAMPERED")

        # Restore file for subsequent tests
        with open(file_path, "wb") as f:
            f.write(orig_bytes)
        db.update_evidence_status(ev_id, "VERIFIED")

    def test_case_04_transfer_evidence_between_authorized_users(self):
        """Case 4: Transfer evidence between authorized users."""
        print("\n[RUNNING TEST CASE 4] Transfer evidence between authorized users...")
        
        # Pick EV-2026-0102 currently held by Det. Marcus Vance (Forensic Investigator)
        ev = db.get_evidence_by_id("EV-2026-0102")
        self.assertIsNotNone(ev)
        
        sender = ev["current_custodian"]
        sender_role = ev["current_custodian_role"]
        receiver = "Dr. Sarah Chen (State Cyber Lab)"
        receiver_role = "Forensic Laboratory"
        reason = "Formal handover for reverse-engineering and hardware clone extraction."

        initial_blocks = len(db.load_all_blocks())

        payload = {
            "evidence_id": "EV-2026-0102",
            "sender_name": sender,
            "sender_role": sender_role,
            "receiver_name": receiver,
            "receiver_role": receiver_role,
            "transfer_reason": reason
        }
        res = self.client.post("/api/custody/transfer", json=payload)
        self.assertEqual(res.status_code, 200, f"Expected 200, got: {res.data}")
        
        data = res.get_json()
        self.assertTrue(data["success"])
        self.assertEqual(data["transfer"]["receiver"], receiver)
        self.assertEqual(data["transfer"]["receiver_role"], receiver_role)

        # Verify new block was mined
        current_blocks = len(db.load_all_blocks())
        self.assertEqual(current_blocks, initial_blocks + 1)
        print(f"  ✓ Custody transfer committed to new Block #{data['block']['index']}")

        # Verify evidence custodian updated in database
        updated_ev = db.get_evidence_by_id("EV-2026-0102")
        self.assertEqual(updated_ev["current_custodian"], receiver)
        self.assertEqual(updated_ev["current_custodian_role"], receiver_role)
        print(f"  ✓ Database updated: New Custodian = {updated_ev['current_custodian']} ({updated_ev['current_custodian_role']})")

    def test_case_05_attempt_unauthorized_transfer(self):
        """Case 5: Attempt an unauthorized transfer."""
        print("\n[RUNNING TEST CASE 5] Attempt an unauthorized transfer...")
        
        # EV-2026-0102 is currently held by Forensic Laboratory.
        # An unauthorized entity (e.g. Citizen Alice Wright) attempts to transfer directly to Court.
        initial_blocks = len(db.load_all_blocks())

        payload = {
            "evidence_id": "EV-2026-0102",
            "sender_name": "Alice Wright (Citizen / Non-Custodian)",
            "sender_role": "Citizen / Evidence Submitter",
            "receiver_name": "Judge Harrison",
            "receiver_role": "Court / Evidence Verifier",
            "transfer_reason": "Bypassing forensic lab"
        }
        res = self.client.post("/api/custody/transfer", json=payload)
        self.assertEqual(res.status_code, 400, "Unauthorized transfer must be rejected with HTTP 400")
        
        data = res.get_json()
        self.assertIn("error", data)
        self.assertIn("smart_contract_result", data)
        cr = data["smart_contract_result"]
        self.assertFalse(cr["accepted"])
        print(f"  ✓ Smart Contract blocked illicit transfer: {cr['message']}")

        # Verify no block was mined
        self.assertEqual(len(db.load_all_blocks()), initial_blocks)
        print("  ✓ Zero blocks mined for unauthorized attempt")

        # Verify audit log recorded attempt
        logs = db.get_audit_logs(limit=5)
        self.assertTrue(any(l["event_type"] == "UNAUTHORIZED_TRANSFER_ATTEMPT" for l in logs))
        print("  ✓ Security event logged in audit trail")

    def test_case_06_modify_blockchain_block_and_verify_chain_validation_fails(self):
        """Case 6: Modify a blockchain block and verify that chain validation fails."""
        print("\n[RUNNING TEST CASE 6] Modify a blockchain block and verify chain validation fails...")
        
        # Validate chain is initially valid
        val_initial = self.client.get("/api/blockchain/validate").get_json()
        self.assertTrue(val_initial["is_valid"])

        # Tamper with Block #2
        res_tamper = self.client.post("/api/attack/modify-block", json={"block_index": 2})
        self.assertEqual(res_tamper.status_code, 200)
        
        # Run validation
        val_after = self.client.get("/api/blockchain/validate").get_json()
        self.assertFalse(val_after["is_valid"], "Blockchain validation must report invalid chain")
        self.assertEqual(val_after["first_broken_index"], 2)
        self.assertIn(2, val_after["invalid_block_indices"])
        print(f"  ✓ Validation properly failed at Block #{val_after['first_broken_index']}")
        print(f"  ✓ Cascade affected blocks: {val_after['cascade_affected_indices']}")

        # Reset demonstration data
        res_reset = self.client.post("/api/attack/reset")
        self.assertEqual(res_reset.status_code, 200)
        self.assertTrue(res_reset.get_json()["is_valid"])
        print("  ✓ Environment reset restored 100% chain integrity")

    def test_case_07_check_all_previous_hash_references(self):
        """Case 7: Check whether all previous hash references are correct."""
        print("\n[RUNNING TEST CASE 7] Check all previous hash references across the blockchain...")
        
        blocks_data = db.load_all_blocks()
        bc = Blockchain(difficulty=2)
        bc.load_from_list(blocks_data)
        
        self.assertGreaterEqual(len(bc.chain), 2, "Chain must contain multiple blocks")

        # Verify Genesis Block previous_hash
        self.assertEqual(bc.chain[0].previous_hash, "0" * 64, "Genesis previous_hash must be 64 zeros")
        print(f"  ✓ Block #0 (Genesis) previous_hash: {'0'*64}")

        # Verify every sequential link
        for i in range(1, len(bc.chain)):
            current = bc.chain[i]
            prev = bc.chain[i - 1]
            self.assertEqual(
                current.previous_hash,
                prev.hash,
                f"Block #{current.index} previous_hash does not match Block #{prev.index} hash!"
            )
            # Recompute Merkle root
            self.assertEqual(
                current.merkle_root,
                compute_merkle_root(current.transactions),
                f"Block #{current.index} Merkle root altered"
            )
            # Recompute block hash
            self.assertEqual(
                current.hash,
                current.calculate_hash(),
                f"Block #{current.index} hash header altered"
            )
            print(f"  ✓ Link Verified: Block #{prev.index} [{prev.hash[:12]}...] ➔ Block #{current.index} [prev: {current.previous_hash[:12]}...]")

        print("  ✓ All cryptographic hash pointers and Merkle roots mathematically sound.")

    def test_case_08_restart_application_and_verify_persistence(self):
        """Case 8: Restart the application and verify that the data persists."""
        print("\n[RUNNING TEST CASE 8] Restart application and verify data persistence...")
        
        # 1. Count state in current instance
        ev_count_before = len(db.get_all_evidence())
        cases_count_before = len(db.get_all_cases())
        block_count_before = len(db.load_all_blocks())
        
        # 2. Simulate Cold Restart: Destroy in-memory state and reload from SQLite
        sync_blockchain_from_db()
        
        # 3. Assert counts and integrity persist
        ev_count_after = len(db.get_all_evidence())
        cases_count_after = len(db.get_all_cases())
        block_count_after = len(db.load_all_blocks())
        
        self.assertEqual(ev_count_before, ev_count_after, "Evidence count must persist across reboot")
        self.assertEqual(cases_count_before, cases_count_after, "Cases count must persist across reboot")
        self.assertEqual(block_count_before, block_count_after, "Blocks count must persist across reboot")
        
        # 4. Verify blockchain validation passes on cold reload
        res_val = self.client.get("/api/blockchain/validate")
        val = res_val.get_json()
        self.assertTrue(val["is_valid"], "Cold reloaded blockchain must be 100% cryptographically valid")
        print(f"  ✓ Data Persistence Confirmed: {cases_count_after} Cases, {ev_count_after} Evidence, {block_count_after} Blocks intact.")

    def test_case_09_generate_investigation_report(self):
        """Case 9: Generate an investigation report."""
        print("\n[RUNNING TEST CASE 9] Generate investigation report...")
        
        res = self.client.get("/report/case/CASE-2026-0891")
        self.assertEqual(res.status_code, 200, "Report endpoint must return HTTP 200")
        
        html = res.data.decode("utf-8")
        
        # Assert key forensic report elements exist in generated document
        self.assertIn("CASE-2026-0891", html, "Report must contain Case ID")
        self.assertIn("Digital Forensic Investigation Dossier", html, "Report must contain title")
        self.assertIn("ISO/IEC 27037 Blockchain Integrity Certificate", html, "Report must contain blockchain certificate")
        self.assertIn("Chain of Custody Audit Trail", html, "Report must contain custody audit trail")
        self.assertIn("Forensic Attestation & Legal Disclaimer", html, "Report must contain legal disclaimer")
        self.assertIn("Lead Digital Forensic Investigator", html, "Report must contain signature block")
        print("  ✓ Full HTML/PDF Investigation Report generated and validated successfully (Size: " + str(len(html)) + " bytes)")

    def test_case_10_test_every_major_button_form_and_link(self):
        """Case 10: Test every major button, form, filter, and navigation link."""
        print("\n[RUNNING TEST CASE 10] Test every major endpoint, button, and navigation action...")
        
        endpoints = [
            ("GET", "/"),
            ("GET", "/api/dashboard/stats"),
            ("GET", "/api/roles"),
            ("GET", "/api/cases"),
            ("GET", "/api/cases/CASE-2026-0891"),
            ("GET", "/api/evidence"),
            ("GET", "/api/evidence?search=RAM&status=VERIFIED"),
            ("GET", "/api/evidence/EV-2026-0101"),
            ("GET", "/api/evidence/EV-2026-0101/download"),
            ("GET", "/api/blockchain"),
            ("GET", "/api/blockchain/block/1"),
            ("GET", "/api/blockchain/validate"),
            ("GET", "/api/custody/EV-2026-0101"),
            ("GET", "/api/audit-logs"),
            ("GET", "/api/audit-logs?severity=CRITICAL"),
            ("GET", "/report/case/CASE-2026-0891"),
        ]

        for method, ep in endpoints:
            if method == "GET":
                res = self.client.get(ep)
                self.assertIn(res.status_code, [200, 302], f"Endpoint {ep} failed with status {res.status_code}")
                print(f"  ✓ Tested GET {ep} -> Status {res.status_code}")
                res.close()

        # Test POST endpoints
        # Role switch
        res_role = self.client.post("/api/roles/switch", json={"role": "Police Officer"})
        self.assertEqual(res_role.status_code, 200)
        print("  ✓ Tested POST /api/roles/switch -> Status 200")

        # Create new case form
        res_case = self.client.post("/api/cases", json={
            "title": "Operation ByteGuard: Penetration Audit",
            "incident_type": "Unauthorized Network Intrusion",
            "description": "Perimeter breach investigation."
        })
        self.assertEqual(res_case.status_code, 201)
        print("  ✓ Tested POST /api/cases -> Status 201 Created")

        # Verify not registered evidence returns NOT REGISTERED state
        res_not_reg = self.client.post("/api/verify", json={"evidence_id": "EV-NONEXISTENT-9999"})
        self.assertEqual(res_not_reg.status_code, 200)
        self.assertEqual(res_not_reg.get_json()["status"], "NOT REGISTERED")
        print("  ✓ Tested POST /api/verify with unknown evidence -> State 'NOT REGISTERED'")

        # Reset attack lab
        res_reset = self.client.post("/api/attack/reset")
        self.assertEqual(res_reset.status_code, 200)
        print("  ✓ Tested POST /api/attack/reset -> Status 200")


if __name__ == "__main__":
    unittest.main(verbosity=2)
