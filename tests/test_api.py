import unittest
import io
import json
from app import app
import database as db
from seed_data import seed_database_and_chain


class TestTraceProofAPI(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()
        seed_database_and_chain()

    def test_dashboard_stats(self):
        res = self.client.get("/api/dashboard/stats")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("total_evidence", data)
        self.assertIn("total_blocks", data)
        self.assertTrue(data["blockchain_status"]["is_valid"])

    def test_role_switch(self):
        res = self.client.post("/api/roles/switch", json={
            "role": "Police Officer",
            "name": "Officer Miller"
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data["success"])
        self.assertEqual(data["current_user"]["role"], "Police Officer")

    def test_evidence_registration_flow(self):
        # Register a new file
        test_content = b"CRIME SCENE ARTIFACT - Network Packet Dump Test"
        data = {
            "title": "Network PCAP Extract",
            "case_id": "CASE-2026-0891",
            "description": "Captured Wireshark traffic from perimeter firewall.",
            "category": "network_pcap",
            "submitted_by": "Officer Miller",
            "submitter_role": "Police Officer",
            "file": (io.BytesIO(test_content), "traffic_dump.pcap")
        }
        res = self.client.post(
            "/api/evidence/register",
            data=data,
            content_type="multipart/form-data"
        )
        self.assertEqual(res.status_code, 201)
        res_data = res.get_json()
        self.assertTrue(res_data["success"])
        ev_id = res_data["evidence"]["evidence_id"]

        # Verify evidence is retrievable
        res_ev = self.client.get(f"/api/evidence/{ev_id}")
        self.assertEqual(res_ev.status_code, 200)
        self.assertEqual(res_ev.get_json()["evidence"]["evidence_id"], ev_id)

    def test_evidence_verification(self):
        # Verify an existing seeded evidence
        res = self.client.post("/api/verify", json={"evidence_id": "EV-2026-0101"})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "VERIFIED")
        self.assertTrue(data["match"])

    def test_attack_lab_scenarios(self):
        # Scenario A: File tampering
        res_tamper = self.client.post("/api/attack/tamper-file", json={
            "evidence_id": "EV-2026-0101",
            "tamper_payload": "FORGED_CONTENT_MALICIOUS"
        })
        self.assertEqual(res_tamper.status_code, 200)
        data_tamper = res_tamper.get_json()
        self.assertEqual(data_tamper["status"], "TAMPER_SUCCESSFUL")

        # Now verify again - should be TAMPERED!
        res_verify = self.client.post("/api/verify", json={"evidence_id": "EV-2026-0101"})
        self.assertEqual(res_verify.status_code, 200)
        self.assertEqual(res_verify.get_json()["status"], "TAMPERED")

        # Scenario B: Unauthorized transfer
        res_unauth = self.client.post("/api/attack/unauthorized-transfer", json={
            "evidence_id": "EV-2026-0102",
            "sender_role": "Citizen / Evidence Submitter",
            "sender_name": "Unknown Submitter",
            "receiver_role": "Court / Evidence Verifier"
        })
        self.assertEqual(res_unauth.status_code, 200)
        self.assertEqual(res_unauth.get_json()["status"], "TRANSFER_REJECTED")

        # Scenario C: Block modification
        res_block = self.client.post("/api/attack/modify-block", json={"block_index": 2})
        self.assertEqual(res_block.status_code, 200)
        self.assertEqual(res_block.get_json()["status"], "BLOCK_TAMPERED")

        # Blockchain validation must now be invalid
        res_val = self.client.get("/api/blockchain/validate")
        self.assertFalse(res_val.get_json()["is_valid"])

        # Reset demonstration environment
        res_reset = self.client.post("/api/attack/reset")
        self.assertEqual(res_reset.status_code, 200)
        self.assertTrue(res_reset.get_json()["is_valid"])


if __name__ == "__main__":
    unittest.main()
