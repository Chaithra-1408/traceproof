import unittest
import json
from blockchain import Blockchain, Block, sha256_hash, compute_merkle_root


class TestTraceProofBlockchain(unittest.TestCase):
    def setUp(self):
        self.bc = Blockchain(difficulty=2)
        self.bc.create_genesis_block()

    def test_genesis_block(self):
        self.assertEqual(len(self.bc.chain), 1)
        genesis = self.bc.chain[0]
        self.assertEqual(genesis.index, 0)
        self.assertEqual(genesis.previous_hash, "0" * 64)
        self.assertTrue(genesis.hash.startswith("00"))
        self.assertTrue(self.bc.is_chain_valid())

    def test_add_blocks(self):
        tx1 = [{
            "tx_id": "TX-01",
            "evidence_id": "EV-100",
            "file_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        }]
        b1 = self.bc.add_block_with_transactions(tx1)
        self.assertEqual(b1.index, 1)
        self.assertEqual(b1.previous_hash, self.bc.chain[0].hash)
        self.assertTrue(b1.hash.startswith("00"))
        self.assertTrue(self.bc.is_chain_valid())

        tx2 = [{
            "tx_id": "TX-02",
            "evidence_id": "EV-101",
            "file_hash": "a591a6d40bf420404a011733cfb7b190d62c65bf0bcda32b57b277d9ad9f146e"
        }]
        b2 = self.bc.add_block_with_transactions(tx2)
        self.assertEqual(b2.index, 2)
        self.assertEqual(b2.previous_hash, b1.hash)
        self.assertTrue(self.bc.is_chain_valid())

    def test_merkle_root_calculation(self):
        txs = [
            {"id": 1, "val": "alpha"},
            {"id": 2, "val": "beta"}
        ]
        root1 = compute_merkle_root(txs)
        self.assertEqual(len(root1), 64)

        # Order / content sensitivity
        txs_modified = [
            {"id": 1, "val": "alpha"},
            {"id": 2, "val": "BETA_MODIFIED"}
        ]
        root2 = compute_merkle_root(txs_modified)
        self.assertNotEqual(root1, root2)

    def test_tampering_detection(self):
        tx = [{"tx_id": "TX-LEGIT", "file_hash": "original_authentic_hash"}]
        self.bc.add_block_with_transactions(tx)
        self.assertTrue(self.bc.is_chain_valid())

        # Tamper with block 1
        tamper_report = self.bc.simulate_block_tampering(1, "file_hash", "tampered_hash_forgery")
        self.assertFalse(self.bc.is_chain_valid())
        val = tamper_report["validation_after_tamper"]
        self.assertIn(1, val["invalid_block_indices"])
        self.assertFalse(val["is_valid"])


if __name__ == "__main__":
    unittest.main()
