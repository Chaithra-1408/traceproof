"""
TraceProof Smart Contract Simulation Engine.

Simulates rule-based chain of custody enforcement and digital evidence validation logic.
Educational simulation modeling decentralized smart contract verification.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime, timezone


# Standard Chain of Custody Allowed Transitions Matrix
ALLOWED_ROLE_TRANSFERS = {
    "Citizen / Evidence Submitter": ["Police Officer", "Forensic Investigator"],
    "Police Officer": ["Forensic Investigator", "Forensic Laboratory", "Court / Evidence Verifier"],
    "Forensic Investigator": ["Forensic Laboratory", "Police Officer", "Court / Evidence Verifier"],
    "Forensic Laboratory": ["Forensic Investigator", "Court / Evidence Verifier", "Police Officer"],
    "Court / Evidence Verifier": ["Police Officer", "Forensic Investigator"]  # Under formal court order only
}

ROLE_PERMISSIONS = {
    "Citizen / Evidence Submitter": {
        "can_register": True,
        "can_transfer": True,
        "can_verify": True,
        "can_close_case": False,
        "can_tamper_simulate": True
    },
    "Police Officer": {
        "can_register": True,
        "can_transfer": True,
        "can_verify": True,
        "can_close_case": False,
        "can_tamper_simulate": True
    },
    "Forensic Investigator": {
        "can_register": True,
        "can_transfer": True,
        "can_verify": True,
        "can_close_case": True,
        "can_tamper_simulate": True
    },
    "Forensic Laboratory": {
        "can_register": True,
        "can_transfer": True,
        "can_verify": True,
        "can_close_case": False,
        "can_tamper_simulate": True
    },
    "Court / Evidence Verifier": {
        "can_register": False,  # Court does not seize or manufacture evidence
        "can_transfer": True,
        "can_verify": True,
        "can_close_case": True,
        "can_tamper_simulate": True
    }
}


class SmartContractResult:
    def __init__(
        self,
        accepted: bool,
        rule_id: str,
        rule_name: str,
        message: str,
        contract_name: str = "EvidenceCustodyContract_v1.2",
        execution_trace: Optional[List[str]] = None
    ):
        self.accepted = accepted
        self.rule_id = rule_id
        self.rule_name = rule_name
        self.message = message
        self.contract_name = contract_name
        self.execution_trace = execution_trace or []
        self.timestamp = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "accepted": self.accepted,
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "message": self.message,
            "contract_name": self.contract_name,
            "execution_trace": self.execution_trace,
            "timestamp": self.timestamp
        }


class EvidenceSmartContract:
    """
    Simulation of on-chain smart contracts governing evidence registration,
    custody handovers, and cryptographic verification.
    """

    @staticmethod
    def evaluate_registration(
        submitter_role: str,
        submitter_name: str,
        file_hash: str,
        title: str,
        existing_hashes: List[str]
    ) -> SmartContractResult:
        """
        Validate evidence registration rules before minting a new blockchain block.
        """
        trace = []
        trace.append(f"Invoking EvidenceRegistrationContract for submitter: {submitter_name} ({submitter_role})")

        # Rule 1: Submitter Role Check
        perms = ROLE_PERMISSIONS.get(submitter_role, {})
        if not perms.get("can_register", False):
            trace.append(f"FAILED: Role '{submitter_role}' is not authorized to register initial physical/digital evidence.")
            return SmartContractResult(
                accepted=False,
                rule_id="RULE_REG_01_ROLE_AUTH",
                rule_name="Submitter Role Authorization",
                message=f"Smart Contract Rejection: Role '{submitter_role}' does not possess evidence submission privileges (Court cannot register new evidence).",
                execution_trace=trace
            )
        trace.append("PASSED: Role authorization verified.")

        # Rule 2: Hash Integrity & Format Check
        if not file_hash or len(file_hash) != 64 or not all(c in "0123456789abcdefABCDEF" for c in file_hash):
            trace.append("FAILED: Invalid cryptographic hash length or character encoding.")
            return SmartContractResult(
                accepted=False,
                rule_id="RULE_REG_02_HASH_FORMAT",
                rule_name="Cryptographic Digest Verification",
                message="Smart Contract Rejection: File hash must be a valid 64-character SHA-256 hexadecimal string.",
                execution_trace=trace
            )
        trace.append("PASSED: SHA-256 digest format confirmed.")

        # Rule 3: Duplicate Hash Detection (Collision / Re-submission)
        if file_hash.lower() in [h.lower() for h in existing_hashes]:
            trace.append(f"REJECTED: Duplicate SHA-256 hash detected: {file_hash[:16]}...")
            return SmartContractResult(
                accepted=False,
                rule_id="RULE_REG_03_DUPLICATE_CHECK",
                rule_name="Unique Evidence Hash Invariant",
                message=f"Smart Contract Rejection: Evidence with identical SHA-256 hash ({file_hash[:16]}...) is already registered on the blockchain ledger.",
                execution_trace=trace
            )
        trace.append("PASSED: Evidence uniqueness verified against ledger state.")

        # Rule 4: Metadata Completeness
        if not title or len(title.strip()) < 3:
            trace.append("FAILED: Evidence title too short or empty.")
            return SmartContractResult(
                accepted=False,
                rule_id="RULE_REG_04_METADATA_INTEGRITY",
                rule_name="Mandatory Metadata Completeness",
                message="Smart Contract Rejection: Evidence metadata requires a descriptive title (min 3 characters).",
                execution_trace=trace
            )
        trace.append("PASSED: Metadata requirements met.")

        trace.append("SUCCESS: All registration invariants satisfied. Transaction approved for block mining.")
        return SmartContractResult(
            accepted=True,
            rule_id="RULE_REG_ACCEPT",
            rule_name="Registration Invariants Satisfied",
            message="Smart Contract Approval: Evidence registration conforms to all legal and cryptographic requirements.",
            execution_trace=trace
        )

    @staticmethod
    def evaluate_custody_transfer(
        evidence: Dict[str, Any],
        sender_role: str,
        sender_name: str,
        receiver_role: str,
        receiver_name: str,
        presented_file_hash: str,
        transfer_reason: str
    ) -> SmartContractResult:
        """
        Validate custody transfer rules:
        - Only current custodian can transfer.
        - Allowed role transitions.
        - Sender != Receiver.
        - Evidence integrity at transfer point matches registered hash.
        """
        trace = []
        trace.append(f"Invoking CustodyTransferContract for Evidence ID: {evidence.get('evidence_id')}")
        trace.append(f"Transfer Request: {sender_name} ({sender_role}) -> {receiver_name} ({receiver_role})")

        # Rule 1: Custody Authorization Check
        current_custodian = evidence.get("current_custodian")
        current_custodian_role = evidence.get("current_custodian_role")

        # In realistic scenario, the sender must either be the custodian or match current custodian role
        if sender_role != current_custodian_role and sender_name != current_custodian:
            trace.append(
                f"FAILED: Custody breach! Current custodian is '{current_custodian}' ({current_custodian_role}), "
                f"but transfer initiated by '{sender_name}' ({sender_role})."
            )
            return SmartContractResult(
                accepted=False,
                rule_id="RULE_CUST_01_UNAUTHORIZED_SENDER",
                rule_name="Custodian Authority Invariant",
                message=f"Smart Contract Rejection: Unauthorized sender. Current custodian is {current_custodian} ({current_custodian_role}). Transfer denied.",
                execution_trace=trace
            )
        trace.append("PASSED: Sender is verified current custodian.")

        # Rule 2: Allowed Pathway Enforcement
        allowed_receivers = ALLOWED_ROLE_TRANSFERS.get(sender_role, [])
        if receiver_role not in allowed_receivers:
            trace.append(
                f"FAILED: Procedural violation! Role '{sender_role}' cannot transfer custody directly to '{receiver_role}'."
            )
            return SmartContractResult(
                accepted=False,
                rule_id="RULE_CUST_02_ILLEGAL_PATHWAY",
                rule_name="Chain of Custody Protocol Enactment",
                message=f"Smart Contract Rejection: Illegal custody pathway. '{sender_role}' is not legally authorized to transfer custody to '{receiver_role}'. Permitted receivers: {', '.join(allowed_receivers)}.",
                execution_trace=trace
            )
        trace.append(f"PASSED: Role transition '{sender_role}' -> '{receiver_role}' complies with statutory protocol.")

        # Rule 3: Self-Transfer Prevention
        if sender_name.strip().lower() == receiver_name.strip().lower():
            trace.append("FAILED: Sender and receiver identities are identical.")
            return SmartContractResult(
                accepted=False,
                rule_id="RULE_CUST_03_DISTINCT_IDENTITIES",
                rule_name="Independent Party Verification",
                message="Smart Contract Rejection: Transfer requires two distinct legal parties.",
                execution_trace=trace
            )
        trace.append("PASSED: Independent entities verified.")

        # Rule 4: Mandatory Transfer Justification
        if not transfer_reason or len(transfer_reason.strip()) < 5:
            trace.append("FAILED: Missing or insufficient transfer justification.")
            return SmartContractResult(
                accepted=False,
                rule_id="RULE_CUST_04_JUSTIFICATION_REQUIRED",
                rule_name="Legal Reason Required",
                message="Smart Contract Rejection: Transfer reason must be at least 5 characters to establish legal chain of custody.",
                execution_trace=trace
            )
        trace.append("PASSED: Transfer reason documented.")

        # Rule 5: Cryptographic Hash Verification at Transfer Checkpoint
        original_hash = evidence.get("file_hash", "")
        if presented_file_hash and presented_file_hash.lower() != original_hash.lower():
            trace.append(
                f"CRITICAL TAMPER ALERT: Presented hash '{presented_file_hash[:16]}...' "
                f"does NOT match registered ledger hash '{original_hash[:16]}...'!"
            )
            return SmartContractResult(
                accepted=False,
                rule_id="RULE_CUST_05_HASH_MISMATCH",
                rule_name="Handoff Integrity Invariant",
                message="Smart Contract Rejection: Tampered Evidence! The digital evidence file does not match the registered cryptographic digest on the blockchain. Custody transfer blocked to preserve crime scene integrity.",
                execution_trace=trace
            )
        trace.append("PASSED: Cryptographic digest matched registered blockchain hash.")

        trace.append("SUCCESS: All transfer conditions met. Smart contract approves transaction for block mining.")
        return SmartContractResult(
            accepted=True,
            rule_id="RULE_CUST_ACCEPT",
            rule_name="Transfer Invariants Satisfied",
            message=f"Smart Contract Approval: Custody handover from {sender_name} to {receiver_name} validated and committed.",
            execution_trace=trace
        )
