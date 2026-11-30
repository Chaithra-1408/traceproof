import hashlib
import json
import time
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Tuple


def sha256_hash(data: str) -> str:
    """Compute standard SHA-256 hash of a string."""
    return hashlib.sha256(data.encode('utf-8')).hexdigest()


def compute_merkle_root(transactions: List[Dict[str, Any]]) -> str:
    """
    Compute Merkle Root for a list of transactions.
    If no transactions exist, returns hash of empty string.
    """
    if not transactions:
        return sha256_hash("EMPTY_BLOCK_TRANSACTIONS")

    # Hash each serialized transaction
    current_level = [
        sha256_hash(json.dumps(tx, sort_keys=True)) for tx in transactions
    ]

    while len(current_level) > 1:
        next_level = []
        for i in range(0, len(current_level), 2):
            left = current_level[i]
            right = current_level[i + 1] if i + 1 < len(current_level) else left
            combined = sha256_hash(left + right)
            next_level.append(combined)
        current_level = next_level

    return current_level[0]


class Block:
    """
    Represents an immutable block in the TraceProof blockchain.
    """
    def __init__(
        self,
        index: int,
        timestamp: str,
        transactions: List[Dict[str, Any]],
        previous_hash: str,
        nonce: int = 0,
        current_hash: Optional[str] = None,
        merkle_root: Optional[str] = None
    ):
        self.index = index
        self.timestamp = timestamp
        self.transactions = transactions
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.merkle_root = merkle_root or compute_merkle_root(transactions)
        self.hash = current_hash or self.calculate_hash()

    def calculate_hash(self) -> str:
        """
        Calculate SHA-256 hash of the block header.
        Header components: index + timestamp + previous_hash + merkle_root + nonce.
        """
        header = f"{self.index}|{self.timestamp}|{self.previous_hash}|{self.merkle_root}|{self.nonce}"
        return sha256_hash(header)

    def mine_block(self, difficulty: int = 2) -> None:
        """
        Simulate Proof-of-Work mining by finding a nonce such that
        the block hash starts with `difficulty` number of zeros.
        """
        prefix = "0" * difficulty
        self.nonce = 0
        while True:
            self.hash = self.calculate_hash()
            if self.hash.startswith(prefix):
                break
            self.nonce += 1

    def to_dict(self) -> Dict[str, Any]:
        """Convert block to dictionary for serialization."""
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": self.transactions,
            "previous_hash": self.previous_hash,
            "hash": self.hash,
            "nonce": self.nonce,
            "merkle_root": self.merkle_root,
            "transaction_count": len(self.transactions)
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Block":
        return cls(
            index=data["index"],
            timestamp=data["timestamp"],
            transactions=data["transactions"],
            previous_hash=data["previous_hash"],
            nonce=data.get("nonce", 0),
            current_hash=data.get("hash"),
            merkle_root=data.get("merkle_root")
        )


class Blockchain:
    """
    TraceProof Custom Blockchain.
    Manages chain integrity, block creation, validation, and attack detection.
    """
    def __init__(self, difficulty: int = 2):
        self.chain: List[Block] = []
        self.difficulty = difficulty
        self.pending_transactions: List[Dict[str, Any]] = []

    def create_genesis_block(self) -> Block:
        """Create the first block in the blockchain."""
        genesis_tx = [{
            "tx_id": "TX-GENESIS-000000",
            "tx_type": "GENESIS_INITIALIZATION",
            "evidence_id": "SYSTEM_ROOT",
            "case_id": "SYSTEM",
            "actor": "SYSTEM_ADMIN",
            "actor_role": "System Architecture",
            "timestamp": "2026-01-01T00:00:00Z",
            "description": "TraceProof Digital Evidence Ledger initialized. Cryptographic integrity protection active.",
            "file_hash": sha256_hash("TraceProof Genesis Cryptographic Anchor")
        }]
        
        genesis_block = Block(
            index=0,
            timestamp="2026-01-01T00:00:00Z",
            transactions=genesis_tx,
            previous_hash="0" * 64,
            nonce=0
        )
        genesis_block.mine_block(self.difficulty)
        self.chain = [genesis_block]
        return genesis_block

    def get_latest_block(self) -> Block:
        """Return the most recent block in the chain."""
        if not self.chain:
            self.create_genesis_block()
        return self.chain[-1]

    def add_transaction(self, transaction: Dict[str, Any]) -> None:
        """Add a transaction to the pending pool."""
        self.pending_transactions.append(transaction)

    def mine_pending_transactions(self) -> Block:
        """
        Package pending transactions into a new block, mine it,
        and append it to the blockchain.
        """
        if not self.chain:
            self.create_genesis_block()

        latest_block = self.get_latest_block()
        new_block = Block(
            index=latest_block.index + 1,
            timestamp=datetime.now(timezone.utc).isoformat(),
            transactions=list(self.pending_transactions),
            previous_hash=latest_block.hash
        )
        new_block.mine_block(self.difficulty)
        self.chain.append(new_block)
        self.pending_transactions = []
        return new_block

    def add_block_with_transactions(self, transactions: List[Dict[str, Any]]) -> Block:
        """Directly mine and append a block with specific transactions."""
        self.pending_transactions = transactions
        return self.mine_pending_transactions()

    def is_chain_valid(self) -> bool:
        """
        Fast check if the blockchain is valid.
        """
        status = self.validate_chain_detailed()
        return status["is_valid"]

    def validate_chain_detailed(self) -> Dict[str, Any]:
        """
        Performs exhaustive forensic verification of the entire blockchain.
        Checks:
        1. Genesis block validity.
        2. Block hash recalculation (tamper detection).
        3. Merkle root integrity.
        4. Hash pointer consistency (previous_hash link).
        5. Proof of work difficulty requirement.
        """
        if not self.chain:
            return {
                "is_valid": False,
                "total_blocks": 0,
                "invalid_block_indices": [],
                "first_broken_index": None,
                "diagnostics": [{"issue": "Blockchain is empty."}]
            }

        diagnostics = []
        invalid_indices = set()
        prefix = "0" * self.difficulty

        # Validate Genesis Block
        genesis = self.chain[0]
        if genesis.index != 0:
            invalid_indices.add(0)
            diagnostics.append({
                "block_index": 0,
                "issue": "Genesis block index is not 0."
            })
        if genesis.previous_hash != "0" * 64:
            invalid_indices.add(0)
            diagnostics.append({
                "block_index": 0,
                "issue": "Genesis block previous_hash is not 64 zeros."
            })
        
        calculated_genesis_merkle = compute_merkle_root(genesis.transactions)
        if genesis.merkle_root != calculated_genesis_merkle:
            invalid_indices.add(0)
            diagnostics.append({
                "block_index": 0,
                "issue": "Genesis block Merkle root altered.",
                "recorded": genesis.merkle_root,
                "recalculated": calculated_genesis_merkle
            })

        calculated_genesis_hash = genesis.calculate_hash()
        if genesis.hash != calculated_genesis_hash:
            invalid_indices.add(0)
            diagnostics.append({
                "block_index": 0,
                "issue": "Genesis block hash mismatch (Data altered!).",
                "recorded": genesis.hash,
                "recalculated": calculated_genesis_hash
            })

        # Validate all subsequent blocks
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i - 1]

            # 1. Check index sequential order
            if current.index != previous.index + 1:
                invalid_indices.add(current.index)
                diagnostics.append({
                    "block_index": current.index,
                    "issue": f"Non-sequential block index. Expected {previous.index + 1}, found {current.index}."
                })

            # 2. Check previous hash pointer
            if current.previous_hash != previous.hash:
                invalid_indices.add(current.index)
                diagnostics.append({
                    "block_index": current.index,
                    "issue": f"Broken Hash Pointer: previous_hash does not match hash of Block #{previous.index}.",
                    "expected_previous_hash": previous.hash,
                    "recorded_previous_hash": current.previous_hash
                })

            # 3. Check Merkle root
            recomputed_merkle = compute_merkle_root(current.transactions)
            if current.merkle_root != recomputed_merkle:
                invalid_indices.add(current.index)
                diagnostics.append({
                    "block_index": current.index,
                    "issue": "Merkle Root mismatch: Transactions payload inside block was altered!",
                    "recorded_merkle": current.merkle_root,
                    "recomputed_merkle": recomputed_merkle
                })

            # 4. Check Block Hash recalculation
            recomputed_hash = current.calculate_hash()
            if current.hash != recomputed_hash:
                invalid_indices.add(current.index)
                diagnostics.append({
                    "block_index": current.index,
                    "issue": "Block Hash mismatch: Block contents or nonce have been manipulated!",
                    "recorded_hash": current.hash,
                    "recomputed_hash": recomputed_hash
                })

            # 5. Check Proof of Work difficulty
            if not current.hash.startswith(prefix):
                invalid_indices.add(current.index)
                diagnostics.append({
                    "block_index": current.index,
                    "issue": f"Proof of Work violated: Hash does not meet difficulty prefix '{prefix}'."
                })

        sorted_invalid = sorted(list(invalid_indices))
        is_valid = len(sorted_invalid) == 0
        first_broken = sorted_invalid[0] if sorted_invalid else None

        # Calculate cascade affected blocks: all blocks after the first broken index are untrusted
        cascade_affected = []
        if first_broken is not None:
            cascade_affected = [b.index for b in self.chain if b.index >= first_broken]

        return {
            "is_valid": is_valid,
            "total_blocks": len(self.chain),
            "invalid_block_indices": sorted_invalid,
            "cascade_affected_indices": cascade_affected,
            "first_broken_index": first_broken,
            "diagnostics": diagnostics
        }

    def simulate_block_tampering(
        self,
        block_index: int,
        modified_field: str = "file_hash",
        tampered_value: str = "TAMPERED_HASH_FORGERY_ATTEMPT_DEADBEEF"
    ) -> Dict[str, Any]:
        """
        Controlled attack simulation:
        Directly alters transaction data in the specified block WITHOUT re-mining.
        This demonstrates how blockchain detects tampering immediately.
        """
        if block_index < 0 or block_index >= len(self.chain):
            raise ValueError(f"Invalid block index: {block_index}")

        target_block = self.chain[block_index]
        original_tx_json = json.dumps(target_block.transactions, sort_keys=True)
        original_merkle = target_block.merkle_root
        original_hash = target_block.hash

        # Modify transaction payload
        if target_block.transactions:
            # Clone and modify first transaction
            tx = dict(target_block.transactions[0])
            if modified_field in tx:
                tx[modified_field] = tampered_value
            elif "data" in tx and isinstance(tx["data"], dict) and modified_field in tx["data"]:
                tx["data"][modified_field] = tampered_value
            else:
                tx[modified_field] = tampered_value
            target_block.transactions[0] = tx

        # Re-run validation to capture exact breakdown
        validation_result = self.validate_chain_detailed()

        return {
            "status": "TAMPERED",
            "tampered_block_index": block_index,
            "original_merkle": original_merkle,
            "original_hash": original_hash,
            "validation_after_tamper": validation_result
        }

    def to_list(self) -> List[Dict[str, Any]]:
        """Return all blocks as a list of dicts."""
        return [b.to_dict() for b in self.chain]

    def load_from_list(self, blocks_data: List[Dict[str, Any]]) -> None:
        """Load blockchain from a list of serialized blocks."""
        self.chain = [Block.from_dict(b) for b in blocks_data]
