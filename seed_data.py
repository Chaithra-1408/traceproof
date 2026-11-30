"""
TraceProof Seed Data Generator.
Populates realistic digital evidence, cybercrime cases, chain-of-custody transactions,
and initial blockchain blocks for live demonstrations.
"""

import os
import hashlib
import json
from datetime import datetime, timedelta
from database import (
    init_db, clear_all_data, create_case, insert_evidence,
    record_custody_transfer, save_block, log_audit_event,
    EVIDENCE_FILES_DIR, TEST_SAMPLES_DIR
)
from blockchain import Blockchain, Block


def compute_sha256_of_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def seed_database_and_chain() -> Blockchain:
    """Wipes and seeds the database with authentic digital forensic records."""
    clear_all_data()
    init_db()

    bc = Blockchain(difficulty=2)
    genesis = bc.create_genesis_block()
    save_block(genesis.to_dict())

    log_audit_event(
        event_type="SYSTEM_GENESIS",
        severity="INFO",
        actor_role="System Architecture",
        actor_name="TraceProof Engine",
        details="Blockchain Genesis Block #0 initialized with SHA-256 cryptographic anchors."
    )

    # 1. Create Cases
    case1 = create_case(
        case_id="CASE-2026-0891",
        title="Operation DarkVault: Corporate Ransomware & Exfiltration",
        description="Investigation into unauthorized penetration of Apex Financial servers, lateral ransomware deployment, and encrypted exfiltration of customer databases.",
        incident_type="Ransomware & Cyber Extortion",
        lead_investigator="Det. Marcus Vance (Cyber Division)",
        status="In Forensic Examination"
    )

    case2 = create_case(
        case_id="CASE-2026-0412",
        title="Operation Phantom Wire: Forged High-Value Authorization",
        description="Cyber fraud incident involving spear-phishing of corporate executives, forged cryptographic signatures, and diverted wire transfers totaling $2.4M.",
        incident_type="Financial Cyber Fraud",
        lead_investigator="Inspector Elena Rostova (Financial Crimes)",
        status="In Judicial Proceedings"
    )

    # 2. Create Sample Evidence Files in Storage
    # Evidence 1: Memory dump logs
    ev1_content = (
        "=== APEX FINANCIAL FORENSIC RAM ARTIFACT ===\n"
        "Timestamp: 2026-02-14T03:14:09Z\n"
        "Host: PROD-SRV-CORE-04\n"
        "Process: 0x48FA powershell.exe -Enc JABjAGwAaQBlAG4AdAAg... [C2 Beacon Active]\n"
        "Connection: 198.51.100.44:443 -> ESTABLISHED\n"
        "Injected DLL: vault_stealer.dll at 0x7FFA21B30000\n"
        "Memory Segment Dump Status: SHA-256 Checksum Verified Authentic\n"
    ).encode("utf-8")
    ev1_filename = "apex_core_ram_dump_0x48fa.log"
    ev1_path = os.path.join(EVIDENCE_FILES_DIR, ev1_filename)
    with open(ev1_path, "wb") as f:
        f.write(ev1_content)
    ev1_hash = compute_sha256_of_bytes(ev1_content)

    # Evidence 2: Server Room Access CSV
    ev2_content = (
        "BadgeID,EmployeeName,Timestamp,DoorID,AccessResult\n"
        "BG-9021,Sarah Jenkins,2026-02-14T02:45:11Z,DOOR-DC-01,AUTHORIZED\n"
        "BG-UNKNOWN,UNREGISTERED_CLONED_RFID,2026-02-14T03:02:18Z,DOOR-DC-01,OVERRIDE_GRANTED\n"
        "BG-4412,Marcus Brody,2026-02-14T03:30:00Z,DOOR-DC-01,AUTHORIZED\n"
    ).encode("utf-8")
    ev2_filename = "server_room_rfid_access_audit.csv"
    ev2_path = os.path.join(EVIDENCE_FILES_DIR, ev2_filename)
    with open(ev2_path, "wb") as f:
        f.write(ev2_content)
    ev2_hash = compute_sha256_of_bytes(ev2_content)

    # Evidence 3: Wire Fraud PDF Authorization Doc
    ev3_content = (
        "%PDF-1.4 Simulated Apex Wire Authorization Order\n"
        "Wire Ref: APX-9981-INTL\n"
        "Beneficiary: Offshore Holding Trust Ltd (Acct: CH-93-0000-8812)\n"
        "Amount: $2,450,000.00 USD\n"
        "Approver: CFO Charles Montgomery (Spoofed Digital Certificate #88190)\n"
        "Timestamp: 2026-01-28T14:19:02Z\n"
    ).encode("utf-8")
    ev3_filename = "wire_authorization_apx9981.pdf"
    ev3_path = os.path.join(EVIDENCE_FILES_DIR, ev3_filename)
    with open(ev3_path, "wb") as f:
        f.write(ev3_content)
    ev3_hash = compute_sha256_of_bytes(ev3_content)

    # Also create reusable test samples in TEST_SAMPLES_DIR for the Attack Lab
    sample_txt = "TraceProof Demonstration Evidence File - Authentic Copy.\nIntegrity: Intact.\nClassification: Restricted Evidence."
    with open(os.path.join(TEST_SAMPLES_DIR, "authentic_document.txt"), "w") as f:
        f.write(sample_txt)

    tampered_sample_txt = "TraceProof Demonstration Evidence File - Authentic Copy.\nIntegrity: FORGED MODIFICATION.\nClassification: Restricted Evidence."
    with open(os.path.join(TEST_SAMPLES_DIR, "tampered_counterpart.txt"), "w") as f:
        f.write(tampered_sample_txt)

    # 3. Register Evidence 1 (Apex RAM Dump) in Block #1
    t1 = "2026-02-14T08:30:00Z"
    tx1 = [{
        "tx_id": "TX-REG-2026-00101",
        "tx_type": "EVIDENCE_REGISTRATION",
        "evidence_id": "EV-2026-0101",
        "case_id": "CASE-2026-0891",
        "file_hash": ev1_hash,
        "file_name": ev1_filename,
        "actor": "Alice Wright (IT Security)",
        "actor_role": "Citizen / Evidence Submitter",
        "timestamp": t1,
        "description": "Volatile RAM artifact captured from compromised server PROD-SRV-CORE-04.",
        "smart_contract_validation": "RULE_REG_ACCEPT"
    }]
    block1 = bc.add_block_with_transactions(tx1)
    save_block(block1.to_dict())

    insert_evidence({
        "evidence_id": "EV-2026-0101",
        "case_id": "CASE-2026-0891",
        "title": "Server Infiltration Volatile RAM Artifact",
        "description": "Full physical memory extract capturing active C2 beacon and injected DLLs during Apex cyber attack.",
        "category": "disk_image",
        "file_name": ev1_filename,
        "file_path": ev1_path,
        "file_size": len(ev1_content),
        "file_hash": ev1_hash,
        "submitted_by": "Alice Wright (IT Security)",
        "submitter_role": "Citizen / Evidence Submitter",
        "current_custodian": "Dr. Sarah Chen (State Cyber Lab)",
        "current_custodian_role": "Forensic Laboratory",
        "registration_block_index": block1.index,
        "registration_timestamp": t1,
        "status": "VERIFIED"
    })

    log_audit_event(
        event_type="EVIDENCE_REGISTERED",
        severity="INFO",
        actor_role="Citizen / Evidence Submitter",
        actor_name="Alice Wright",
        details=f"Evidence EV-2026-0101 committed to Block #{block1.index}. SHA-256: {ev1_hash[:16]}..."
    )

    # Chain of Custody Step 1: Alice Wright (Citizen) -> Officer Miller (Police)
    t1_tr1 = "2026-02-14T09:15:00Z"
    tx_cust1 = [{
        "tx_id": "TX-CUST-2026-001",
        "tx_type": "CUSTODY_TRANSFER",
        "evidence_id": "EV-2026-0101",
        "case_id": "CASE-2026-0891",
        "sender": "Alice Wright (IT Security)",
        "sender_role": "Citizen / Evidence Submitter",
        "receiver": "Officer John Miller (First Responder)",
        "receiver_role": "Police Officer",
        "evidence_hash": ev1_hash,
        "transfer_reason": "Formal intake of digital media from reporting enterprise victim.",
        "timestamp": t1_tr1,
        "smart_contract_validation": "RULE_CUST_ACCEPT"
    }]
    block2 = bc.add_block_with_transactions(tx_cust1)
    save_block(block2.to_dict())

    record_custody_transfer({
        "transfer_id": "TR-2026-001",
        "evidence_id": "EV-2026-0101",
        "sender": "Alice Wright (IT Security)",
        "sender_role": "Citizen / Evidence Submitter",
        "receiver": "Officer John Miller (First Responder)",
        "receiver_role": "Police Officer",
        "transfer_reason": "Formal intake of digital media from reporting enterprise victim.",
        "evidence_hash": ev1_hash,
        "timestamp": t1_tr1,
        "block_index": block2.index,
        "transaction_id": "TX-CUST-2026-001",
        "smart_contract_rule": "RULE_CUST_ACCEPT",
        "status": "VALIDATED"
    })

    # Chain of Custody Step 2: Officer Miller -> Det. Marcus Vance (Forensic Investigator)
    t1_tr2 = "2026-02-14T11:00:00Z"
    tx_cust2 = [{
        "tx_id": "TX-CUST-2026-002",
        "tx_type": "CUSTODY_TRANSFER",
        "evidence_id": "EV-2026-0101",
        "case_id": "CASE-2026-0891",
        "sender": "Officer John Miller (First Responder)",
        "sender_role": "Police Officer",
        "receiver": "Det. Marcus Vance (Cyber Division)",
        "receiver_role": "Forensic Investigator",
        "evidence_hash": ev1_hash,
        "transfer_reason": "Handover to lead detective for forensic triage and analysis.",
        "timestamp": t1_tr2,
        "smart_contract_validation": "RULE_CUST_ACCEPT"
    }]
    block3 = bc.add_block_with_transactions(tx_cust2)
    save_block(block3.to_dict())

    record_custody_transfer({
        "transfer_id": "TR-2026-002",
        "evidence_id": "EV-2026-0101",
        "sender": "Officer John Miller (First Responder)",
        "sender_role": "Police Officer",
        "receiver": "Det. Marcus Vance (Cyber Division)",
        "receiver_role": "Forensic Investigator",
        "transfer_reason": "Handover to lead detective for forensic triage and analysis.",
        "evidence_hash": ev1_hash,
        "timestamp": t1_tr2,
        "block_index": block3.index,
        "transaction_id": "TX-CUST-2026-002",
        "smart_contract_rule": "RULE_CUST_ACCEPT",
        "status": "VALIDATED"
    })

    # Chain of Custody Step 3: Det. Vance -> Dr. Sarah Chen (Forensic Laboratory)
    t1_tr3 = "2026-02-15T09:30:00Z"
    tx_cust3 = [{
        "tx_id": "TX-CUST-2026-003",
        "tx_type": "CUSTODY_TRANSFER",
        "evidence_id": "EV-2026-0101",
        "case_id": "CASE-2026-0891",
        "sender": "Det. Marcus Vance (Cyber Division)",
        "sender_role": "Forensic Investigator",
        "receiver": "Dr. Sarah Chen (State Cyber Lab)",
        "receiver_role": "Forensic Laboratory",
        "evidence_hash": ev1_hash,
        "transfer_reason": "Advanced malware reverse-engineering and C2 payload extraction in clean room.",
        "timestamp": t1_tr3,
        "smart_contract_validation": "RULE_CUST_ACCEPT"
    }]
    block4 = bc.add_block_with_transactions(tx_cust3)
    save_block(block4.to_dict())

    record_custody_transfer({
        "transfer_id": "TR-2026-003",
        "evidence_id": "EV-2026-0101",
        "sender": "Det. Marcus Vance (Cyber Division)",
        "sender_role": "Forensic Investigator",
        "receiver": "Dr. Sarah Chen (State Cyber Lab)",
        "receiver_role": "Forensic Laboratory",
        "transfer_reason": "Advanced malware reverse-engineering and C2 payload extraction in clean room.",
        "evidence_hash": ev1_hash,
        "timestamp": t1_tr3,
        "block_index": block4.index,
        "transaction_id": "TX-CUST-2026-003",
        "smart_contract_rule": "RULE_CUST_ACCEPT",
        "status": "VALIDATED"
    })

    # 4. Register Evidence 2 (RFID Server Room Log) in Block #5
    t2 = "2026-02-15T14:00:00Z"
    tx2 = [{
        "tx_id": "TX-REG-2026-00102",
        "tx_type": "EVIDENCE_REGISTRATION",
        "evidence_id": "EV-2026-0102",
        "case_id": "CASE-2026-0891",
        "file_hash": ev2_hash,
        "file_name": ev2_filename,
        "actor": "Det. Marcus Vance (Cyber Division)",
        "actor_role": "Forensic Investigator",
        "timestamp": t2,
        "description": "Server room physical access control logs showing unauthorized RFID override.",
        "smart_contract_validation": "RULE_REG_ACCEPT"
    }]
    block5 = bc.add_block_with_transactions(tx2)
    save_block(block5.to_dict())

    insert_evidence({
        "evidence_id": "EV-2026-0102",
        "case_id": "CASE-2026-0891",
        "title": "Data Center Physical RFID Badge Access Log",
        "description": "Physical access logs recording cloned RFID door override during cyber intrusion window.",
        "category": "document",
        "file_name": ev2_filename,
        "file_path": ev2_path,
        "file_size": len(ev2_content),
        "file_hash": ev2_hash,
        "submitted_by": "Det. Marcus Vance (Cyber Division)",
        "submitter_role": "Forensic Investigator",
        "current_custodian": "Det. Marcus Vance (Cyber Division)",
        "current_custodian_role": "Forensic Investigator",
        "registration_block_index": block5.index,
        "registration_timestamp": t2,
        "status": "VERIFIED"
    })

    # 5. Register Evidence 3 (Wire Fraud PDF) in Block #6 (Case 2)
    t3 = "2026-02-16T10:15:00Z"
    tx3 = [{
        "tx_id": "TX-REG-2026-00201",
        "tx_type": "EVIDENCE_REGISTRATION",
        "evidence_id": "EV-2026-0201",
        "case_id": "CASE-2026-0412",
        "file_hash": ev3_hash,
        "file_name": ev3_filename,
        "actor": "Inspector Elena Rostova",
        "actor_role": "Forensic Investigator",
        "timestamp": t3,
        "description": "Digitally forged wire authorization document with spoofed cryptographic signature.",
        "smart_contract_validation": "RULE_REG_ACCEPT"
    }]
    block6 = bc.add_block_with_transactions(tx3)
    save_block(block6.to_dict())

    insert_evidence({
        "evidence_id": "EV-2026-0201",
        "case_id": "CASE-2026-0412",
        "title": "Forged $2.45M Wire Transfer Authorization Slip",
        "description": "Recovered electronic wire transfer document containing forged executive signatures.",
        "category": "document",
        "file_name": ev3_filename,
        "file_path": ev3_path,
        "file_size": len(ev3_content),
        "file_hash": ev3_hash,
        "submitted_by": "Inspector Elena Rostova",
        "submitter_role": "Forensic Investigator",
        "current_custodian": "Judge Harrison (Federal Court)",
        "current_custodian_role": "Court / Evidence Verifier",
        "registration_block_index": block6.index,
        "registration_timestamp": t3,
        "status": "VERIFIED"
    })

    # Custody Transfer for EV-2026-0201 to Court
    t3_tr1 = "2026-02-17T11:00:00Z"
    tx_cust4 = [{
        "tx_id": "TX-CUST-2026-004",
        "tx_type": "CUSTODY_TRANSFER",
        "evidence_id": "EV-2026-0201",
        "case_id": "CASE-2026-0412",
        "sender": "Inspector Elena Rostova",
        "sender_role": "Forensic Investigator",
        "receiver": "Judge Harrison (Federal Court)",
        "receiver_role": "Court / Evidence Verifier",
        "evidence_hash": ev3_hash,
        "transfer_reason": "Submission as Exhibit A in federal wire fraud preliminary hearing.",
        "timestamp": t3_tr1,
        "smart_contract_validation": "RULE_CUST_ACCEPT"
    }]
    block7 = bc.add_block_with_transactions(tx_cust4)
    save_block(block7.to_dict())

    record_custody_transfer({
        "transfer_id": "TR-2026-004",
        "evidence_id": "EV-2026-0201",
        "sender": "Inspector Elena Rostova",
        "sender_role": "Forensic Investigator",
        "receiver": "Judge Harrison (Federal Court)",
        "receiver_role": "Court / Evidence Verifier",
        "transfer_reason": "Submission as Exhibit A in federal wire fraud preliminary hearing.",
        "evidence_hash": ev3_hash,
        "timestamp": t3_tr1,
        "block_index": block7.index,
        "transaction_id": "TX-CUST-2026-004",
        "smart_contract_rule": "RULE_CUST_ACCEPT",
        "status": "VALIDATED"
    })

    log_audit_event(
        event_type="SYSTEM_SEED",
        severity="SUCCESS",
        actor_role="Forensic Investigator",
        actor_name="TraceProof Seeder",
        details="Realistic demonstration cases, authentic evidence, and 7 blockchain blocks populated successfully."
    )

    return bc


if __name__ == "__main__":
    blockchain = seed_database_and_chain()
    print(f"Database and Blockchain seeded successfully! Total blocks: {len(blockchain.chain)}")
    print(f"Chain validity check: {blockchain.is_chain_valid()}")
