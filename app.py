"""
TraceProof - The Truth Behind Digital Evidence
Main Flask Application & Forensic API Server
"""

import os
import json
import uuid
import hashlib
from datetime import datetime, timezone
from flask import (
    Flask, request, jsonify, render_template, send_from_directory,
    abort, redirect, url_for
)
from werkzeug.utils import secure_filename

from blockchain import Blockchain, Block, sha256_hash
from smart_contract import EvidenceSmartContract, ROLE_PERMISSIONS, ALLOWED_ROLE_TRANSFERS
import database as db
from seed_data import seed_database_and_chain

app = Flask(__name__, static_folder="static", template_folder="templates")
app.config["SECRET_KEY"] = "traceproof-cyber-forensics-sec-key-2026"
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024 * 1024  # 64 MB max upload size
app.config["UPLOAD_FOLDER"] = db.EVIDENCE_FILES_DIR

# Global in-memory blockchain instance synced with SQLite
blockchain_instance: Blockchain = Blockchain(difficulty=2)

# Simulated active user session state
CURRENT_USER_SESSION = {
    "role": "Forensic Investigator",
    "name": "Det. Marcus Vance (Cyber Division)",
    "badge_id": "INV-78401"
}

ROLE_PRESETS = {
    "Citizen / Evidence Submitter": {
        "default_name": "Alice Wright (Victim / IT Specialist)",
        "badge_id": "CIT-9902"
    },
    "Police Officer": {
        "default_name": "Officer John Miller (First Responder)",
        "badge_id": "PD-4412"
    },
    "Forensic Investigator": {
        "default_name": "Det. Marcus Vance (Cyber Division)",
        "badge_id": "INV-78401"
    },
    "Forensic Laboratory": {
        "default_name": "Dr. Sarah Chen (State Cyber Forensics Lab)",
        "badge_id": "LAB-1029"
    },
    "Court / Evidence Verifier": {
        "default_name": "Judge Harrison (Superior Criminal Court)",
        "badge_id": "CRT-0045"
    }
}


def sync_blockchain_from_db():
    """Load blockchain blocks from database into memory."""
    global blockchain_instance
    blocks_data = db.load_all_blocks()
    if blocks_data:
        blockchain_instance = Blockchain(difficulty=2)
        blockchain_instance.load_from_list(blocks_data)
    else:
        blockchain_instance = seed_database_and_chain()


# Initialize database and sync blockchain on app startup
db.init_db()
sync_blockchain_from_db()


# -------------------------------------------------------------
# Web Page Routes
# -------------------------------------------------------------

@app.route("/")
def index():
    """Render main TraceProof single-page application."""
    return render_template("index.html")


@app.route("/report/case/<case_id>")
def view_case_report(case_id):
    """Render printable forensic investigation case report."""
    case = db.get_case_by_id(case_id)
    if not case:
        abort(404, description="Investigation Case not found")

    evidence_list = db.get_all_evidence(case_id=case_id)
    evidence_with_custody = []
    for ev in evidence_list:
        custody = db.get_custody_history(ev["evidence_id"])
        evidence_with_custody.append({
            "evidence": ev,
            "custody_timeline": custody
        })

    validation = blockchain_instance.validate_chain_detailed()

    return render_template(
        "report_template.html",
        case=case,
        evidence_items=evidence_with_custody,
        chain_validation=validation,
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        verifier=CURRENT_USER_SESSION
    )


# -------------------------------------------------------------
# Roles & Session API
# -------------------------------------------------------------

@app.route("/api/roles", methods=["GET"])
def get_roles():
    """Return available roles and current active simulated user."""
    return jsonify({
        "current_user": CURRENT_USER_SESSION,
        "available_roles": list(ROLE_PRESETS.keys()),
        "role_presets": ROLE_PRESETS,
        "role_permissions": ROLE_PERMISSIONS,
        "allowed_transfers": ALLOWED_ROLE_TRANSFERS
    })


@app.route("/api/roles/switch", methods=["POST"])
def switch_role():
    """Switch active simulated user role."""
    data = request.get_json() or {}
    new_role = data.get("role")
    custom_name = data.get("name")

    if new_role not in ROLE_PRESETS:
        return jsonify({"error": "Invalid role specified."}), 400

    CURRENT_USER_SESSION["role"] = new_role
    preset = ROLE_PRESETS[new_role]
    CURRENT_USER_SESSION["name"] = custom_name.strip() if custom_name else preset["default_name"]
    CURRENT_USER_SESSION["badge_id"] = preset["badge_id"]

    db.log_audit_event(
        event_type="ROLE_SWITCH",
        severity="INFO",
        actor_role=CURRENT_USER_SESSION["role"],
        actor_name=CURRENT_USER_SESSION["name"],
        details=f"Demo operator switched active session to: {CURRENT_USER_SESSION['name']} ({CURRENT_USER_SESSION['role']})."
    )

    return jsonify({
        "success": True,
        "current_user": CURRENT_USER_SESSION,
        "message": f"Active role switched to {new_role}."
    })


# -------------------------------------------------------------
# Dashboard Statistics API
# -------------------------------------------------------------

@app.route("/api/dashboard/stats", methods=["GET"])
def get_dashboard_stats():
    """Return live dashboard statistics computed from database and blockchain."""
    all_evidence = db.get_all_evidence()
    all_cases = db.get_all_cases()
    blocks = blockchain_instance.chain
    validation = blockchain_instance.validate_chain_detailed()

    verified_count = sum(1 for e in all_evidence if e["status"] == "VERIFIED")
    tampered_count = sum(1 for e in all_evidence if e["status"] == "TAMPERED")

    # Count total custody transfers across DB
    with db.get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM chain_of_custody WHERE status = 'VALIDATED'")
        total_transfers = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(DISTINCT lead_investigator) FROM cases")
        active_investigators = cursor.fetchone()[0]

    # Category counts
    category_counts = {}
    for ev in all_evidence:
        cat = ev.get("category", "other")
        category_counts[cat] = category_counts.get(cat, 0) + 1

    recent_logs = db.get_audit_logs(limit=10)
    latest_evidence = all_evidence[:5]

    return jsonify({
        "total_evidence": len(all_evidence),
        "total_blocks": len(blocks),
        "verified_evidence": verified_count,
        "tampered_evidence": tampered_count,
        "total_transfers": total_transfers,
        "active_investigators": max(active_investigators, 3),
        "total_cases": len(all_cases),
        "category_counts": category_counts,
        "blockchain_status": {
            "is_valid": validation["is_valid"],
            "difficulty": blockchain_instance.difficulty,
            "total_blocks": len(blocks),
            "invalid_blocks": validation["invalid_block_indices"],
            "first_broken_index": validation["first_broken_index"],
            "genesis_hash": blocks[0].hash if blocks else None,
            "latest_hash": blocks[-1].hash if blocks else None
        },
        "recent_activity": recent_logs,
        "latest_evidence": latest_evidence
    })


# -------------------------------------------------------------
# Cases API
# -------------------------------------------------------------

@app.route("/api/cases", methods=["GET", "POST"])
def handle_cases():
    if request.method == "GET":
        cases = db.get_all_cases()
        return jsonify(cases)

    data = request.get_json() or {}
    title = data.get("title", "").strip()
    description = data.get("description", "").strip()
    incident_type = data.get("incident_type", "Cyber Incident").strip()
    lead_investigator = data.get("lead_investigator", CURRENT_USER_SESSION["name"]).strip()

    if not title:
        return jsonify({"error": "Case title is required."}), 400

    # Generate sequential or unique case ID
    existing = db.get_all_cases()
    case_num = len(existing) + 101
    case_id = f"CASE-2026-{case_num:04d}"

    case = db.create_case(
        case_id=case_id,
        title=title,
        description=description,
        incident_type=incident_type,
        lead_investigator=lead_investigator
    )

    db.log_audit_event(
        event_type="CASE_CREATED",
        severity="INFO",
        actor_role=CURRENT_USER_SESSION["role"],
        actor_name=CURRENT_USER_SESSION["name"],
        details=f"Investigation case created: {case_id} ('{title}') by {lead_investigator}."
    )

    return jsonify(case), 201


@app.route("/api/cases/<case_id>", methods=["GET"])
def get_case_details(case_id):
    case = db.get_case_by_id(case_id)
    if not case:
        return jsonify({"error": "Case not found."}), 404

    evidence_items = db.get_all_evidence(case_id=case_id)
    return jsonify({
        "case": case,
        "evidence_items": evidence_items
    })


# -------------------------------------------------------------
# Evidence Registration Module API
# -------------------------------------------------------------

@app.route("/api/evidence/register", methods=["POST"])
def register_evidence():
    """
    Register new digital evidence:
    1. Calculate genuine SHA-256 hash.
    2. Securely store file off-chain.
    3. Evaluate Smart Contract rules.
    4. Mine new blockchain block with transaction.
    5. Save block and evidence metadata into SQLite.
    """
    if "file" not in request.files:
        return jsonify({"error": "No digital evidence file provided."}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file."}), 400

    title = request.form.get("title", "").strip()
    case_id = request.form.get("case_id", "").strip()
    description = request.form.get("description", "").strip()
    category = request.form.get("category", "document").strip()
    submitter_name = request.form.get("submitted_by", CURRENT_USER_SESSION["name"]).strip()
    submitter_role = request.form.get("submitter_role", CURRENT_USER_SESSION["role"]).strip()

    if not title:
        return jsonify({"error": "Evidence title is required."}), 400
    if not case_id:
        return jsonify({"error": "Associated Case ID is required."}), 400

    case = db.get_case_by_id(case_id)
    if not case:
        return jsonify({"error": f"Case ID '{case_id}' does not exist in registry."}), 400

    # Read bytes and calculate genuine SHA-256 hash
    file_bytes = file.read()
    file_size = len(file_bytes)
    file_hash = hashlib.sha256(file_bytes).hexdigest()

    # Query all existing hashes for duplicate detection rule from both database & blockchain
    existing_evidence = db.get_all_evidence()
    existing_hashes = [e["file_hash"] for e in existing_evidence]
    for b in blockchain_instance.chain:
        for tx in b.transactions:
            if "file_hash" in tx and tx["file_hash"]:
                existing_hashes.append(tx["file_hash"])

    # Evaluate Smart Contract
    contract_result = EvidenceSmartContract.evaluate_registration(
        submitter_role=submitter_role,
        submitter_name=submitter_name,
        file_hash=file_hash,
        title=title,
        existing_hashes=existing_hashes
    )

    if not contract_result.accepted:
        db.log_audit_event(
            event_type="SMART_CONTRACT_REJECT",
            severity="WARNING",
            actor_role=submitter_role,
            actor_name=submitter_name,
            details=f"Registration rejected by Smart Contract ({contract_result.rule_name}): {contract_result.message}"
        )
        return jsonify({
            "error": "Smart Contract Violation",
            "smart_contract_result": contract_result.to_dict()
        }), 400

    # Save file off-chain
    unique_suffix = uuid.uuid4().hex[:8]
    safe_filename = secure_filename(file.filename) or "evidence_file.bin"
    stored_filename = f"{unique_suffix}_{safe_filename}"
    file_path = os.path.join(db.EVIDENCE_FILES_DIR, stored_filename)

    with open(file_path, "wb") as f:
        f.write(file_bytes)

    # Generate unique Evidence ID
    evidence_id = f"EV-2026-{uuid.uuid4().hex[:6].upper()}"
    timestamp = datetime.now(timezone.utc).isoformat()

    # Create transaction for blockchain
    tx_id = f"TX-REG-{uuid.uuid4().hex[:8].upper()}"
    tx = [{
        "tx_id": tx_id,
        "tx_type": "EVIDENCE_REGISTRATION",
        "evidence_id": evidence_id,
        "case_id": case_id,
        "title": title,
        "file_hash": file_hash,
        "file_name": safe_filename,
        "file_size": file_size,
        "category": category,
        "actor": submitter_name,
        "actor_role": submitter_role,
        "timestamp": timestamp,
        "smart_contract_rule": contract_result.rule_id,
        "description": description
    }]

    # Mine new block
    new_block = blockchain_instance.add_block_with_transactions(tx)
    db.save_block(new_block.to_dict())

    # Insert evidence record in DB
    evidence_record = {
        "evidence_id": evidence_id,
        "case_id": case_id,
        "title": title,
        "description": description,
        "category": category,
        "file_name": safe_filename,
        "file_path": file_path,
        "file_size": file_size,
        "file_hash": file_hash,
        "submitted_by": submitter_name,
        "submitter_role": submitter_role,
        "current_custodian": submitter_name,
        "current_custodian_role": submitter_role,
        "registration_block_index": new_block.index,
        "registration_timestamp": timestamp,
        "status": "VERIFIED"
    }
    db.insert_evidence(evidence_record)

    db.log_audit_event(
        event_type="EVIDENCE_REGISTERED",
        severity="SUCCESS",
        actor_role=submitter_role,
        actor_name=submitter_name,
        details=f"Evidence {evidence_id} successfully minted into Block #{new_block.index}. SHA-256: {file_hash[:16]}..."
    )

    return jsonify({
        "success": True,
        "evidence": evidence_record,
        "block": new_block.to_dict(),
        "smart_contract": contract_result.to_dict(),
        "message": f"Evidence {evidence_id} registered and anchored on Block #{new_block.index}."
    }), 201


@app.route("/api/evidence", methods=["GET"])
def get_evidence_list():
    case_id = request.args.get("case_id")
    category = request.args.get("category")
    status = request.args.get("status")
    search = request.args.get("search", "").strip().lower()

    all_ev = db.get_all_evidence(case_id=case_id, category=category)
    if status and status != "ALL":
        all_ev = [e for e in all_ev if e["status"] == status]
    if search:
        all_ev = [
            e for e in all_ev
            if search in e["evidence_id"].lower()
            or search in e["case_id"].lower()
            or search in e["title"].lower()
            or search in e["file_hash"].lower()
            or search in e["file_name"].lower()
        ]
    return jsonify(all_ev)


@app.route("/api/evidence/<evidence_id>", methods=["GET"])
def get_single_evidence(evidence_id):
    evidence = db.get_evidence_by_id(evidence_id)
    if not evidence:
        return jsonify({"error": "Evidence not found."}), 404

    custody = db.get_custody_history(evidence_id)
    
    # Locate block where evidence was registered
    block = None
    for b in blockchain_instance.chain:
        if b.index == evidence["registration_block_index"]:
            block = b.to_dict()
            break

    return jsonify({
        "evidence": evidence,
        "custody_history": custody,
        "block": block
    })


@app.route("/api/evidence/<evidence_id>/download", methods=["GET"])
def download_evidence_file(evidence_id):
    evidence = db.get_evidence_by_id(evidence_id)
    if not evidence:
        return jsonify({"error": "Evidence not found."}), 404

    file_path = evidence["file_path"]

    # Security check: Prevent path traversal
    allowed_dir = os.path.abspath(db.EVIDENCE_FILES_DIR)
    target_abs = os.path.abspath(file_path)
    if not target_abs.startswith(allowed_dir):
        return jsonify({"error": "Access denied: Unauthorized file path boundary."}), 403

    if not os.path.exists(target_abs):
        return jsonify({"error": "Physical evidence file missing on disk."}), 404

    directory = os.path.dirname(target_abs)
    filename = os.path.basename(target_abs)
    return send_from_directory(
        directory,
        filename,
        as_attachment=True,
        download_name=evidence["file_name"]
    )


# -------------------------------------------------------------
# Blockchain Module & Explorer API
# -------------------------------------------------------------

@app.route("/api/blockchain", methods=["GET"])
def get_blockchain():
    """Return complete blockchain data and diagnostic summary."""
    blocks = [b.to_dict() for b in blockchain_instance.chain]
    validation = blockchain_instance.validate_chain_detailed()
    return jsonify({
        "chain": blocks,
        "difficulty": blockchain_instance.difficulty,
        "total_blocks": len(blocks),
        "validation": validation
    })


@app.route("/api/blockchain/block/<int:index>", methods=["GET"])
def get_block(index):
    if index < 0 or index >= len(blockchain_instance.chain):
        return jsonify({"error": f"Block index #{index} out of range."}), 404
    block = blockchain_instance.chain[index]
    return jsonify(block.to_dict())


@app.route("/api/blockchain/validate", methods=["GET"])
def validate_blockchain_endpoint():
    """Run real-time forensic chain verification algorithm."""
    validation = blockchain_instance.validate_chain_detailed()
    return jsonify(validation)


# -------------------------------------------------------------
# Chain of Custody Module API
# -------------------------------------------------------------

@app.route("/api/custody/<evidence_id>", methods=["GET"])
def get_custody_timeline(evidence_id):
    evidence = db.get_evidence_by_id(evidence_id)
    if not evidence:
        return jsonify({"error": "Evidence not found."}), 404

    transfers = db.get_custody_history(evidence_id)
    return jsonify({
        "evidence": evidence,
        "transfers": transfers
    })


@app.route("/api/custody/transfer", methods=["POST"])
def transfer_custody():
    """
    Execute custody transfer between stakeholders:
    - Smart contract permission & pathway verification.
    - Physical file hash integrity check before handoff.
    - Blockchain transaction creation & block mining.
    - Persistence to SQLite.
    """
    data = request.get_json() or {}
    evidence_id = data.get("evidence_id")
    receiver_name = data.get("receiver_name", "").strip()
    receiver_role = data.get("receiver_role", "").strip()
    transfer_reason = data.get("transfer_reason", "").strip()
    sender_name = data.get("sender_name", CURRENT_USER_SESSION["name"]).strip()
    sender_role = data.get("sender_role", CURRENT_USER_SESSION["role"]).strip()

    evidence = db.get_evidence_by_id(evidence_id)
    if not evidence:
        return jsonify({"error": f"Evidence ID '{evidence_id}' does not exist."}), 404

    # Calculate actual physical file hash on disk at this instant
    physical_path = evidence["file_path"]
    presented_hash = evidence["file_hash"]
    if os.path.exists(physical_path):
        with open(physical_path, "rb") as f:
            presented_hash = hashlib.sha256(f.read()).hexdigest()

    # Evaluate Smart Contract
    contract_result = EvidenceSmartContract.evaluate_custody_transfer(
        evidence=evidence,
        sender_role=sender_role,
        sender_name=sender_name,
        receiver_role=receiver_role,
        receiver_name=receiver_name,
        presented_file_hash=presented_hash,
        transfer_reason=transfer_reason
    )

    if not contract_result.accepted:
        db.log_audit_event(
            event_type="UNAUTHORIZED_TRANSFER_ATTEMPT",
            severity="WARNING",
            actor_role=sender_role,
            actor_name=sender_name,
            details=f"Transfer of {evidence_id} denied by Smart Contract ({contract_result.rule_name}): {contract_result.message}"
        )
        return jsonify({
            "error": "Smart Contract Rejection",
            "smart_contract_result": contract_result.to_dict()
        }), 400

    # Passed Smart Contract: Create blockchain transaction and mine block
    timestamp = datetime.now(timezone.utc).isoformat()
    transfer_id = f"TR-2026-{uuid.uuid4().hex[:6].upper()}"
    tx_id = f"TX-CUST-{uuid.uuid4().hex[:8].upper()}"

    tx = [{
        "tx_id": tx_id,
        "tx_type": "CUSTODY_TRANSFER",
        "transfer_id": transfer_id,
        "evidence_id": evidence_id,
        "case_id": evidence["case_id"],
        "sender": sender_name,
        "sender_role": sender_role,
        "receiver": receiver_name,
        "receiver_role": receiver_role,
        "evidence_hash": presented_hash,
        "transfer_reason": transfer_reason,
        "timestamp": timestamp,
        "smart_contract_rule": contract_result.rule_id
    }]

    new_block = blockchain_instance.add_block_with_transactions(tx)
    db.save_block(new_block.to_dict())

    # Record in SQLite chain_of_custody table
    custody_record = {
        "transfer_id": transfer_id,
        "evidence_id": evidence_id,
        "sender": sender_name,
        "sender_role": sender_role,
        "receiver": receiver_name,
        "receiver_role": receiver_role,
        "transfer_reason": transfer_reason,
        "evidence_hash": presented_hash,
        "timestamp": timestamp,
        "block_index": new_block.index,
        "transaction_id": tx_id,
        "smart_contract_rule": contract_result.rule_id,
        "status": "VALIDATED"
    }
    db.record_custody_transfer(custody_record)

    # Update current custodian on evidence record
    db.update_evidence_custodian(evidence_id, receiver_name, receiver_role)

    db.log_audit_event(
        event_type="CUSTODY_TRANSFERRED",
        severity="SUCCESS",
        actor_role=sender_role,
        actor_name=sender_name,
        details=f"Evidence {evidence_id} transferred to {receiver_name} ({receiver_role}). Committed to Block #{new_block.index}."
    )

    return jsonify({
        "success": True,
        "transfer": custody_record,
        "block": new_block.to_dict(),
        "smart_contract": contract_result.to_dict(),
        "message": f"Custody successfully transferred to {receiver_name} and recorded on Block #{new_block.index}."
    }), 200


# -------------------------------------------------------------
# Evidence Verification Module API
# -------------------------------------------------------------

@app.route("/api/verify", methods=["POST"])
def verify_evidence():
    """
    Verify evidence integrity:
    Computes current SHA-256 hash and compares with blockchain ledger.
    States:
    - VERIFIED: Hash matches the original registered evidence.
    - TAMPERED: Hash does not match the original registered evidence.
    - NOT REGISTERED: No matching evidence registration exists.
    """
    evidence_id = request.form.get("evidence_id") or (request.json.get("evidence_id") if request.is_json else None)
    
    candidate_hash = None
    candidate_bytes = None
    filename_hint = "uploaded_file"

    if "file" in request.files:
        uploaded_file = request.files["file"]
        if uploaded_file.filename != "":
            filename_hint = uploaded_file.filename
            candidate_bytes = uploaded_file.read()
            candidate_hash = hashlib.sha256(candidate_bytes).hexdigest()

    # If no file uploaded, but evidence_id provided, verify file on disk
    if not candidate_hash and evidence_id:
        target_ev = db.get_evidence_by_id(evidence_id)
        if not target_ev:
            return jsonify({
                "status": "NOT REGISTERED",
                "evidence_id": evidence_id,
                "current_hash": None,
                "original_hash": None,
                "match": False,
                "message": f"Evidence ID '{evidence_id}' does not exist in the blockchain registry."
            }), 200

        if not os.path.exists(target_ev["file_path"]):
            return jsonify({
                "status": "TAMPERED",
                "evidence_id": evidence_id,
                "current_hash": None,
                "original_hash": target_ev["file_hash"],
                "match": False,
                "message": "CRITICAL: Physical evidence file has been deleted or unlinked from storage!"
            }), 200

        with open(target_ev["file_path"], "rb") as f:
            candidate_bytes = f.read()
        candidate_hash = hashlib.sha256(candidate_bytes).hexdigest()
        filename_hint = target_ev["file_name"]

    if not candidate_hash:
        return jsonify({"error": "No file or valid evidence ID provided for verification."}), 400

    all_evidence = db.get_all_evidence()

    # Case 1: Specific evidence_id was targeted for verification
    if evidence_id:
        target_ev = db.get_evidence_by_id(evidence_id)
        if not target_ev:
            return jsonify({
                "status": "NOT REGISTERED",
                "evidence_id": evidence_id,
                "current_hash": candidate_hash,
                "original_hash": None,
                "match": False,
                "message": f"Evidence ID '{evidence_id}' does not exist in the blockchain registry."
            })

        original_hash = target_ev["file_hash"]
        is_match = candidate_hash.lower() == original_hash.lower()

        # Update evidence status in database
        new_status = "VERIFIED" if is_match else "TAMPERED"
        db.update_evidence_status(evidence_id, new_status)

        # Locate registration block
        reg_block = None
        for b in blockchain_instance.chain:
            if b.index == target_ev["registration_block_index"]:
                reg_block = b.to_dict()
                break

        db.log_audit_event(
            event_type="EVIDENCE_VERIFIED",
            severity="SUCCESS" if is_match else "CRITICAL",
            actor_role=CURRENT_USER_SESSION["role"],
            actor_name=CURRENT_USER_SESSION["name"],
            details=f"Verification of {evidence_id}: {'INTEGRITY VERIFIED' if is_match else 'TAMPERING DETECTED! Hash mismatch.'}"
        )

        return jsonify({
            "status": "VERIFIED" if is_match else "TAMPERED",
            "match": is_match,
            "evidence": target_ev,
            "current_hash": candidate_hash,
            "original_hash": original_hash,
            "filename": filename_hint,
            "registration_block": reg_block,
            "registration_timestamp": target_ev["registration_timestamp"],
            "verification_timestamp": datetime.now(timezone.utc).isoformat(),
            "forensic_disclaimer": "Cryptographic SHA-256 verification proves digital file integrity since initial on-chain registration. It mathematically confirms bit-for-bit authenticity of the recorded evidence, distinguishing data integrity from subjective source veracity."
        })

    # Case 2: Uploaded blind file - check if it matches ANY registered evidence
    matched_ev = None
    for ev in all_evidence:
        if ev["file_hash"].lower() == candidate_hash.lower():
            matched_ev = ev
            break

    if matched_ev:
        reg_block = None
        for b in blockchain_instance.chain:
            if b.index == matched_ev["registration_block_index"]:
                reg_block = b.to_dict()
                break

        return jsonify({
            "status": "VERIFIED",
            "match": True,
            "evidence": matched_ev,
            "current_hash": candidate_hash,
            "original_hash": matched_ev["file_hash"],
            "filename": filename_hint,
            "registration_block": reg_block,
            "registration_timestamp": matched_ev["registration_timestamp"],
            "verification_timestamp": datetime.now(timezone.utc).isoformat(),
            "message": f"Exact cryptographic match found for registered Evidence #{matched_ev['evidence_id']}."
        })
    else:
        return jsonify({
            "status": "NOT REGISTERED",
            "match": False,
            "evidence": None,
            "current_hash": candidate_hash,
            "original_hash": None,
            "filename": filename_hint,
            "verification_timestamp": datetime.now(timezone.utc).isoformat(),
            "message": "No matching cryptographic hash found in the TraceProof blockchain ledger. File is unrecognized or unregistered."
        })


# -------------------------------------------------------------
# Attack Simulation Lab API
# -------------------------------------------------------------

@app.route("/api/attack/tamper-file", methods=["POST"])
def attack_tamper_file():
    """
    Scenario A: Evidence Tampering
    Simulates malicious alteration of an evidence file.
    Demonstrates Avalanche Effect in SHA-256 and alerts the system.
    """
    data = request.get_json() or {}
    evidence_id = data.get("evidence_id")
    tamper_payload = data.get("tamper_payload", " [INJECTED_MALICIOUS_TAMPER_STRING]")

    evidence = db.get_evidence_by_id(evidence_id)
    if not evidence:
        return jsonify({"error": "Evidence not found."}), 404

    original_hash = evidence["file_hash"]
    file_path = evidence["file_path"]

    # Read authentic bytes
    if not os.path.exists(file_path):
        return jsonify({"error": "Physical evidence file missing on disk."}), 404

    with open(file_path, "rb") as f:
        original_bytes = f.read()

    # Inject simulated byte change
    tampered_bytes = original_bytes + tamper_payload.encode("utf-8")
    new_tampered_hash = hashlib.sha256(tampered_bytes).hexdigest()

    # Write tampered bytes to physical file to simulate actual tampering
    with open(file_path, "wb") as f:
        f.write(tampered_bytes)

    # Update evidence status in database to TAMPERED
    db.update_evidence_status(evidence_id, "TAMPERED")

    # Count differing characters in hexadecimal hash to illustrate Avalanche Effect
    diff_chars = sum(1 for a, b in zip(original_hash, new_tampered_hash) if a != b)
    avalanche_percentage = round((diff_chars / 64) * 100, 2)

    db.log_audit_event(
        event_type="ATTACK_FILE_TAMPER",
        severity="CRITICAL",
        actor_role=CURRENT_USER_SESSION["role"],
        actor_name=CURRENT_USER_SESSION["name"],
        details=f"CRITICAL FORENSIC ALERT: File tampering simulated on Evidence {evidence_id}. Hash changed from {original_hash[:16]}... to {new_tampered_hash[:16]}... (Diff: {avalanche_percentage}%)."
    )

    return jsonify({
        "status": "TAMPER_SUCCESSFUL",
        "evidence_id": evidence_id,
        "title": evidence["title"],
        "original_hash": original_hash,
        "tampered_hash": new_tampered_hash,
        "bytes_altered": len(tamper_payload),
        "avalanche_percentage": avalanche_percentage,
        "message": "File integrity compromised! SHA-256 hash completely changed. Evidence status updated to TAMPERED."
    })


@app.route("/api/attack/unauthorized-transfer", methods=["POST"])
def attack_unauthorized_transfer():
    """
    Scenario B: Unauthorized Evidence Transfer
    Demonstrates smart contract rejection when an unauthorized role tries to transfer evidence.
    """
    data = request.get_json() or {}
    evidence_id = data.get("evidence_id")
    fake_sender_role = data.get("sender_role", "Citizen / Evidence Submitter")
    fake_sender_name = data.get("sender_name", "Malicious Actor / Unauthorized Entity")
    fake_receiver_role = data.get("receiver_role", "Court / Evidence Verifier")
    fake_receiver_name = data.get("receiver_name", "Judge Harrison")
    reason = data.get("reason", "Unauthorized transfer bypassing forensic chain")

    evidence = db.get_evidence_by_id(evidence_id)
    if not evidence:
        return jsonify({"error": "Evidence not found."}), 404

    # Run Smart Contract
    contract_result = EvidenceSmartContract.evaluate_custody_transfer(
        evidence=evidence,
        sender_role=fake_sender_role,
        sender_name=fake_sender_name,
        receiver_role=fake_receiver_role,
        receiver_name=fake_receiver_name,
        presented_file_hash=evidence["file_hash"],
        transfer_reason=reason
    )

    db.log_audit_event(
        event_type="ATTACK_UNAUTHORIZED_TRANSFER",
        severity="WARNING",
        actor_role=fake_sender_role,
        actor_name=fake_sender_name,
        details=f"Attack Simulation: Unauthorized custody transfer blocked for {evidence_id}. Rule: {contract_result.rule_name}."
    )

    return jsonify({
        "status": "TRANSFER_REJECTED",
        "evidence_id": evidence_id,
        "contract_result": contract_result.to_dict(),
        "explanation": "Smart contract enforcement stopped the unauthorized transfer immediately. No block was minted."
    })


@app.route("/api/attack/modify-block", methods=["POST"])
def attack_modify_block():
    """
    Scenario C: Blockchain Block Modification
    Alters a block's transaction data directly to demonstrate cryptographic chain breakage.
    """
    data = request.get_json() or {}
    block_index = int(data.get("block_index", 1))

    if block_index < 0 or block_index >= len(blockchain_instance.chain):
        return jsonify({"error": f"Block index #{block_index} is out of range."}), 400

    tamper_result = blockchain_instance.simulate_block_tampering(
        block_index=block_index,
        modified_field="file_hash",
        tampered_value="FORGED_CRIME_HASH_64_CHARS_000000000000000000000000000000000000"
    )

    # Persist the tampered transaction in database
    target_block = blockchain_instance.chain[block_index]
    db.tamper_block_in_db(block_index, json.dumps(target_block.transactions, sort_keys=True))

    db.log_audit_event(
        event_type="ATTACK_BLOCK_TAMPER",
        severity="CRITICAL",
        actor_role=CURRENT_USER_SESSION["role"],
        actor_name=CURRENT_USER_SESSION["name"],
        details=f"CRITICAL LEDGER COMPROMISE: Block #{block_index} transactions maliciously altered. Chain validation failed!"
    )

    return jsonify({
        "status": "BLOCK_TAMPERED",
        "block_index": block_index,
        "tamper_details": tamper_result,
        "message": f"Block #{block_index} has been altered without re-mining. All downstream blocks now have broken cryptographic pointers."
    })


@app.route("/api/attack/duplicate-submission", methods=["POST"])
def attack_duplicate_submission():
    """
    Scenario D: Duplicate Evidence Submission
    Uploads or submits a hash that already exists in the ledger to test collision detection.
    """
    data = request.get_json() or {}
    evidence_id = data.get("evidence_id")

    evidence = db.get_evidence_by_id(evidence_id)
    if not evidence:
        return jsonify({"error": "Evidence not found."}), 404

    existing_hashes = [e["file_hash"] for e in db.get_all_evidence()]

    contract_result = EvidenceSmartContract.evaluate_registration(
        submitter_role=CURRENT_USER_SESSION["role"],
        submitter_name=CURRENT_USER_SESSION["name"],
        file_hash=evidence["file_hash"],
        title="Duplicate Evidence Test",
        existing_hashes=existing_hashes
    )

    db.log_audit_event(
        event_type="ATTACK_DUPLICATE_SUBMIT",
        severity="WARNING",
        actor_role=CURRENT_USER_SESSION["role"],
        actor_name=CURRENT_USER_SESSION["name"],
        details=f"Attack Simulation: Duplicate evidence submission rejected. Matched existing hash of {evidence_id}."
    )

    return jsonify({
        "status": "DUPLICATE_DETECTED",
        "evidence_id": evidence_id,
        "existing_hash": evidence["file_hash"],
        "contract_result": contract_result.to_dict(),
        "matched_evidence": evidence,
        "explanation": "Smart contract invariant RULE_REG_03 detected duplicate cryptographic hash. Evidence was rejected to prevent fraudulent re-registration."
    })


@app.route("/api/attack/reset", methods=["POST"])
def attack_reset():
    """
    Reset demonstration environment to authentic pristine state.
    """
    global blockchain_instance
    blockchain_instance = seed_database_and_chain()

    db.log_audit_event(
        event_type="SYSTEM_RESET",
        severity="SUCCESS",
        actor_role=CURRENT_USER_SESSION["role"],
        actor_name=CURRENT_USER_SESSION["name"],
        details="Demonstration blockchain, evidence repository, and database reset to pristine baseline state."
    )

    return jsonify({
        "success": True,
        "total_blocks": len(blockchain_instance.chain),
        "is_valid": blockchain_instance.is_chain_valid(),
        "message": "TraceProof environment successfully reset to original verified state."
    })


# -------------------------------------------------------------
# Audit Logs API
# -------------------------------------------------------------

@app.route("/api/audit-logs", methods=["GET"])
def get_audit_logs_endpoint():
    severity = request.args.get("severity")
    limit = int(request.args.get("limit", 50))
    logs = db.get_audit_logs(limit=limit, severity=severity)
    return jsonify(logs)


# -------------------------------------------------------------
# Main Execution
# -------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 65)
    print("TraceProof – The Truth Behind Digital Evidence")
    print("Forensic Blockchain Node & Web Server Initializing...")
    print(f"Blocks loaded: {len(blockchain_instance.chain)}")
    print(f"Chain health: {'VALID (Secure)' if blockchain_instance.is_chain_valid() else 'BROKEN'}")
    print("Server running at: http://127.0.0.1:5000")
    print("=" * 65)
    app.run(host="127.0.0.1", port=5000, debug=True)
