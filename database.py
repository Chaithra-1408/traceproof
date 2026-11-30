"""
TraceProof SQLite Database Manager & Persistence Layer.
Handles Case, Evidence, Custody, Blockchain, and Security Audit persistence.
"""

import sqlite3
import json
import os
import shutil
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(__file__), "traceproof.db")
UPLOADS_DIR = os.path.join(os.path.dirname(__file__), "uploads")
EVIDENCE_FILES_DIR = os.path.join(UPLOADS_DIR, "evidence_files")
TEST_SAMPLES_DIR = os.path.join(UPLOADS_DIR, "test_samples")


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Initialize database tables."""
    os.makedirs(EVIDENCE_FILES_DIR, exist_ok=True)
    os.makedirs(TEST_SAMPLES_DIR, exist_ok=True)

    with get_db() as conn:
        cursor = conn.cursor()

        # 1. Cases Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cases (
                case_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT,
                incident_type TEXT NOT NULL,
                status TEXT NOT NULL,
                lead_investigator TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        # 2. Evidence Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS evidence (
                evidence_id TEXT PRIMARY KEY,
                case_id TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                category TEXT NOT NULL,
                file_name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                file_hash TEXT NOT NULL,
                submitted_by TEXT NOT NULL,
                submitter_role TEXT NOT NULL,
                current_custodian TEXT NOT NULL,
                current_custodian_role TEXT NOT NULL,
                registration_block_index INTEGER NOT NULL,
                registration_timestamp TEXT NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY (case_id) REFERENCES cases(case_id)
            )
        """)

        # 3. Chain of Custody Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chain_of_custody (
                transfer_id TEXT PRIMARY KEY,
                evidence_id TEXT NOT NULL,
                sender TEXT NOT NULL,
                sender_role TEXT NOT NULL,
                receiver TEXT NOT NULL,
                receiver_role TEXT NOT NULL,
                transfer_reason TEXT NOT NULL,
                evidence_hash TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                block_index INTEGER NOT NULL,
                transaction_id TEXT NOT NULL,
                smart_contract_rule TEXT,
                status TEXT NOT NULL,
                FOREIGN KEY (evidence_id) REFERENCES evidence(evidence_id)
            )
        """)

        # 4. Blockchain Blocks Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS blockchain_blocks (
                block_index INTEGER PRIMARY KEY,
                timestamp TEXT NOT NULL,
                previous_hash TEXT NOT NULL,
                current_hash TEXT NOT NULL,
                nonce INTEGER NOT NULL,
                merkle_root TEXT NOT NULL,
                data_json TEXT NOT NULL
            )
        """)

        # 5. Audit Log Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                actor_role TEXT NOT NULL,
                actor_name TEXT NOT NULL,
                details TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
        """)

        conn.commit()


# --- Case Operations ---

def create_case(
    case_id: str,
    title: str,
    description: str,
    incident_type: str,
    lead_investigator: str,
    status: str = "Under Investigation"
) -> Dict[str, Any]:
    created_at = datetime.now(timezone.utc).isoformat()
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO cases (case_id, title, description, incident_type, status, lead_investigator, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (case_id, title, description, incident_type, status, lead_investigator, created_at))
        conn.commit()
    return get_case_by_id(case_id)


def get_all_cases() -> List[Dict[str, Any]]:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM cases ORDER BY created_at DESC")
        rows = cursor.fetchall()
        return [dict(r) for r in rows]


def get_case_by_id(case_id: str) -> Optional[Dict[str, Any]]:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,))
        row = cursor.fetchone()
        if not row:
            return None
        case_data = dict(row)
        # Fetch associated evidence count
        cursor.execute("SELECT COUNT(*) FROM evidence WHERE case_id = ?", (case_id,))
        case_data["evidence_count"] = cursor.fetchone()[0]
        return case_data


# --- Evidence Operations ---

def insert_evidence(evidence_data: Dict[str, Any]) -> None:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO evidence (
                evidence_id, case_id, title, description, category,
                file_name, file_path, file_size, file_hash,
                submitted_by, submitter_role, current_custodian, current_custodian_role,
                registration_block_index, registration_timestamp, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            evidence_data["evidence_id"],
            evidence_data["case_id"],
            evidence_data["title"],
            evidence_data.get("description", ""),
            evidence_data["category"],
            evidence_data["file_name"],
            evidence_data["file_path"],
            evidence_data["file_size"],
            evidence_data["file_hash"],
            evidence_data["submitted_by"],
            evidence_data["submitter_role"],
            evidence_data["current_custodian"],
            evidence_data["current_custodian_role"],
            evidence_data["registration_block_index"],
            evidence_data["registration_timestamp"],
            evidence_data.get("status", "VERIFIED")
        ))
        conn.commit()


def get_all_evidence(case_id: Optional[str] = None, category: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_db() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM evidence WHERE 1=1"
        params = []
        if case_id:
            query += " AND case_id = ?"
            params.append(case_id)
        if category:
            query += " AND category = ?"
            params.append(category)
        query += " ORDER BY registration_timestamp DESC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [dict(r) for r in rows]


def get_evidence_by_id(evidence_id: str) -> Optional[Dict[str, Any]]:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM evidence WHERE evidence_id = ?", (evidence_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def update_evidence_custodian(
    evidence_id: str,
    new_custodian: str,
    new_custodian_role: str
) -> None:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE evidence
            SET current_custodian = ?, current_custodian_role = ?
            WHERE evidence_id = ?
        """, (new_custodian, new_custodian_role, evidence_id))
        conn.commit()


def update_evidence_status(evidence_id: str, status: str) -> None:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE evidence SET status = ? WHERE evidence_id = ?", (status, evidence_id))
        conn.commit()


# --- Custody Operations ---

def record_custody_transfer(custody_data: Dict[str, Any]) -> None:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO chain_of_custody (
                transfer_id, evidence_id, sender, sender_role, receiver, receiver_role,
                transfer_reason, evidence_hash, timestamp, block_index,
                transaction_id, smart_contract_rule, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            custody_data["transfer_id"],
            custody_data["evidence_id"],
            custody_data["sender"],
            custody_data["sender_role"],
            custody_data["receiver"],
            custody_data["receiver_role"],
            custody_data["transfer_reason"],
            custody_data["evidence_hash"],
            custody_data["timestamp"],
            custody_data["block_index"],
            custody_data["transaction_id"],
            custody_data.get("smart_contract_rule", "RULE_CUST_ACCEPT"),
            custody_data.get("status", "VALIDATED")
        ))
        conn.commit()


def get_custody_history(evidence_id: str) -> List[Dict[str, Any]]:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM chain_of_custody
            WHERE evidence_id = ?
            ORDER BY timestamp ASC
        """, (evidence_id,))
        rows = cursor.fetchall()
        return [dict(r) for r in rows]


# --- Blockchain Persistence Operations ---

def save_block(block_dict: Dict[str, Any]) -> None:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO blockchain_blocks (
                block_index, timestamp, previous_hash, current_hash, nonce, merkle_root, data_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            block_dict["index"],
            block_dict["timestamp"],
            block_dict["previous_hash"],
            block_dict["hash"],
            block_dict["nonce"],
            block_dict["merkle_root"],
            json.dumps(block_dict["transactions"], sort_keys=True)
        ))
        conn.commit()


def load_all_blocks() -> List[Dict[str, Any]]:
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM blockchain_blocks ORDER BY block_index ASC")
        rows = cursor.fetchall()
        blocks = []
        for r in rows:
            blocks.append({
                "index": r["block_index"],
                "timestamp": r["timestamp"],
                "previous_hash": r["previous_hash"],
                "hash": r["current_hash"],
                "nonce": r["nonce"],
                "merkle_root": r["merkle_root"],
                "transactions": json.loads(r["data_json"])
            })
        return blocks


def tamper_block_in_db(block_index: int, new_transactions_json: str) -> None:
    """Simulate block tampering in the persistent database."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE blockchain_blocks
            SET data_json = ?
            WHERE block_index = ?
        """, (new_transactions_json, block_index))
        conn.commit()


# --- Audit Log Operations ---

def log_audit_event(
    event_type: str,
    severity: str,
    actor_role: str,
    actor_name: str,
    details: str
) -> None:
    timestamp = datetime.now(timezone.utc).isoformat()
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO audit_logs (event_type, severity, actor_role, actor_name, details, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (event_type, severity, actor_role, actor_name, details, timestamp))
        conn.commit()


def get_audit_logs(limit: int = 50, severity: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_db() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM audit_logs WHERE 1=1"
        params = []
        if severity and severity != "ALL":
            query += " AND severity = ?"
            params.append(severity)
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [dict(r) for r in rows]


# --- System Reset Operations ---

def clear_all_data() -> None:
    """Drop and recreate all tables and wipe uploaded files."""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("DROP TABLE IF EXISTS audit_logs")
        cursor.execute("DROP TABLE IF EXISTS blockchain_blocks")
        cursor.execute("DROP TABLE IF EXISTS chain_of_custody")
        cursor.execute("DROP TABLE IF EXISTS evidence")
        cursor.execute("DROP TABLE IF EXISTS cases")
        conn.commit()
    
    # Wipe evidence files but keep directory
    if os.path.exists(EVIDENCE_FILES_DIR):
        for f in os.listdir(EVIDENCE_FILES_DIR):
            file_path = os.path.join(EVIDENCE_FILES_DIR, f)
            if os.path.isfile(file_path):
                os.remove(file_path)

    init_db()
