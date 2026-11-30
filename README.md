# TraceProof – The Truth Behind Digital Evidence
### A Blockchain-Powered Digital Evidence Integrity & Chain of Custody Simulation Platform

---

## 1. Project Overview

**TraceProof** is a scenario-based digital forensics and blockchain simulation web application designed to demonstrate how blockchain technology preserves the cryptographic integrity of digital evidence and maintains an immutable chain of custody throughout cybercrime investigations.

In traditional digital forensics, evidence integrity is vulnerable to:
- Evidence tampering or bit-level alteration by rogue insiders.
- Broken chain of custody due to falsified physical sign-in sheets.
- Unauthorized transfers between non-credentialed entities.
- Lack of transparent audit trails for court presentation.

TraceProof solves these issues by creating a custom Proof-of-Work blockchain that:
1. **Stores Evidence Off-Chain & Hashes On-Chain**: Preserves storage efficiency while guaranteeing mathematical immutability.
2. **Enforces Smart Contracts**: Automatically checks statutory role pathways and verifies that the current custodian is authorized to transfer evidence.
3. **Detects Tampering via SHA-256 Avalanche Effect**: Instantly highlights any altered evidence files or corrupted blockchain blocks.
4. **Visualizes the Cryptographic Ledger**: Provides an interactive blockchain explorer connecting block headers, Merkle roots, and hash pointer links.

---

## 2. Technology Stack

- **Backend**: Python 3.10+ / 3.15 with **Flask**.
- **Blockchain Engine**: Custom Python blockchain written from scratch (`blockchain.py`), using `hashlib` for SHA-256 cryptographic hashing, Merkle tree computation, and Proof-of-Work (PoW) consensus.
- **Smart Contract Engine**: Educational rule evaluation engine (`smart_contract.py`) simulating on-chain verification invariants.
- **Database**: **SQLite** (`traceproof.db`) with relational integrity for cases, evidence metadata, chain of custody logs, blocks, and security audits.
- **Frontend**: Clean Vanilla **HTML5, CSS3, JavaScript (ES6+)**.
- **Cybersecurity Theme**: Dark Navy / Deep Black canvas with electric cyan, neon blue, emerald green (valid), and crimson red (tamper alert) accents.
- **Testing**: Python standard `unittest` suite (15 unit and integration tests).

---

## 3. Project Folder Structure

```
traceproof/
├── app.py                      # Flask backend entry point & RESTful API endpoints
├── blockchain.py               # Custom Blockchain engine (Blocks, SHA-256, PoW, Merkle, Validation)
├── smart_contract.py           # Educational Smart Contract rule validation engine
├── database.py                 # SQLite database persistence layer & connection manager
├── seed_data.py                # Database and blockchain demo seeder with realistic cyber cases
├── requirements.txt            # Minimal dependencies (Flask, Werkzeug)
├── README.md                   # Comprehensive project documentation & demo guide
├── uploads/                    # Off-chain evidence storage directory
│   ├── evidence_files/         # Registered evidence files (memory dumps, logs, audio, pdfs)
│   └── test_samples/           # Reusable test files for Attack Simulation Lab
├── static/
│   ├── css/
│   │   ├── style.css           # Modern cybersecurity theme, components, cards, tables, modals
│   │   └── animations.css      # Glowing borders, pulses, diff highlighter, mining spinner
│   └── js/
│       ├── app.js              # Application state, navbar switcher, role switching, toasts
│       ├── dashboard.js        # KPI statistics, category distribution, recent activity feed
│       ├── blockchain_view.js  # Interactive visual blockchain explorer & block graph
│       ├── custody.js          # Chain of custody timeline & smart contract transfer modal
│       ├── verifier.js         # Forensic verification lab & character-by-character hash diff
│       ├── attack_lab.js       # Attack simulation scenarios (A, B, C, D) & 1-click reset
│       └── cases.js            # Case management, dossier inspector & evidence catalog
├── templates/
│   ├── index.html              # Main single-page cybersecurity forensic command center
│   └── report_template.html    # Standalone printable ISO/IEC 27037 forensic PDF report
└── tests/
    ├── test_blockchain.py      # Unit tests for block mining, Merkle roots, and tampering detection
    ├── test_smart_contract.py  # Unit tests for custody authorization and duplicate hash rules
    └── test_api.py             # Integration tests for all REST API endpoints
```

---

## 4. Installation & Setup Instructions

### Prerequisites
- Python 3.10 or higher.
- `pip` package manager.

### Step 1: Navigate to the Project Directory
```powershell
cd C:\Users\DELL\.gemini\antigravity\scratch\traceproof
```

### Step 2: Install Minimal Dependencies
```powershell
pip install -r requirements.txt
```

### Step 3: Run Automated Test Suite (Optional but Recommended)
Run the 15 built-in unit and integration tests to verify that hashing, blockchain validation, and smart contracts function without errors:
```powershell
python -m unittest discover tests
```

### Step 4: Start the TraceProof Forensic Server
```powershell
python app.py
```

### Step 5: Open in Web Browser
Navigate to:
```
http://127.0.0.1:5000
```

---

## 5. Detailed Module Explanations

### 5.1 Main Dashboard
- **Live KPI Cards**: Displays actual database and ledger counts: Total Evidence Files, Total Blockchain Blocks Mined, Verified Authentic Evidence, Tampered Evidence, Total Custody Transfers, and Active Investigators.
- **Blockchain Network Health Bar**: Real-time diagnostic pill indicating `LEDGER: SECURE (100%)` or `CHAIN BROKEN (BLOCK #X TAMPERED)`.
- **Category Breakdown**: Visual progress bars categorizing RAM/disk images, server logs, network packet captures (PCAP), CCTV footage, and financial documents.
- **Recent Investigation Activity Feed**: Live stream of forensic events with severity tags (`INFO`, `SUCCESS`, `WARNING`, `CRITICAL`).

### 5.2 Simulated User Roles
An interactive role selector in the top-right navbar enables seamless switching between the 5 key stakeholders:
1. **Citizen / Evidence Submitter**: Victim or enterprise IT analyst reporting a cyber incident. Can register initial evidence and hand it over to police.
2. **Police Officer**: First responder seizing physical/digital artifacts at the crime scene.
3. **Forensic Investigator**: Lead detective performing digital forensic triage, memory extraction, and case management.
4. **Forensic Laboratory**: Specialized cyber forensics lab (reverse engineering, clean room analysis).
5. **Court / Evidence Verifier**: Presiding judge or evidence clerk who verifies cryptographic proofs before trial admission.

### 5.3 Evidence Registration Module
- Allows uploading digital evidence files (up to 64 MB).
- Computes genuine **SHA-256** hash of the file bytes.
- Stores the physical file **off-chain** in `uploads/evidence_files/`.
- Evaluates Smart Contract rules (checking submitter permissions and detecting duplicate hashes).
- Packages evidence metadata, unique Evidence ID (`EV-2026-XXXX`), file hash, case association, and timestamp into a transaction.
- Mines a new block on the blockchain and updates the database.

### 5.4 Blockchain Simulation Module & Visual Explorer
- **Block Schema**:
  - `index`: Sequential block height.
  - `timestamp`: ISO 8601 UTC timestamp.
  - `transactions`: List of verified transactions.
  - `previous_hash`: 64-character SHA-256 hash pointer to predecessor block.
  - `hash`: Current block header digest (`index + timestamp + previous_hash + merkle_root + nonce`).
  - `nonce`: Proof-of-Work counter satisfying the leading zeros difficulty requirement.
  - `merkle_root`: Merkle tree hash of the transaction list.
- **Visual Explorer**: Horizontally scrollable interconnected block cards with directional arrow pointers. Click any block to view its complete payload, transaction details, and Proof-of-Work nonce.
- **Live Chain Validation**: Runs `validate_chain_detailed()` to verify every block header, Merkle root, and hash pointer link. If tampered, broken blocks turn crimson red and subsequent blocks are flagged with cascade failure warnings.

### 5.5 Chain of Custody Module
- Tracks the physical and legal handover of digital evidence between stakeholders.
- For each transfer, records:
  - `Evidence ID`, `Sender`, `Receiver`, `Sender Role`, `Receiver Role`, `Reason`, `Timestamp`, and `Evidence Hash at handoff`.
- Automatically executes smart contract validation before mining a custody block:
  - Checks if sender is the verified current custodian.
  - Enforces permitted statutory transfer pathways (e.g. Citizen ➔ Police ➔ Investigator ➔ Lab ➔ Court).
  - Recalculates the disk file's hash to ensure the evidence has not degraded or been modified prior to transfer.

### 5.6 Evidence Verification Module
- Provides dual-mode cryptographic verification:
  - **Mode A (File Re-upload)**: Upload any file from disk to test whether its SHA-256 matches any registered evidence in the ledger.
  - **Mode B (Archive Check)**: Select an existing registered evidence item to verify its current state on disk.
- **Three Verifiable States**:
  - `VERIFIED`: Glowing green badge. 100% cryptographic match with the registered block hash.
  - `TAMPERED`: Pulsing red alert. Highlights character-by-character hexadecimal differences between original and current hashes.
  - `NOT REGISTERED`: Amber warning indicating the file hash does not exist on the ledger.
- **Forensic Disclaimer**: Prominently highlights that blockchain verifies *data integrity post-seizure*, distinguishing mathematical integrity from subjective witness veracity.

### 5.7 Attack Simulation Lab
Interactive laboratory with 4 realistic cyber attack scenarios:
- **Scenario A (Evidence Tampering)**: Select an evidence file and inject a modified byte payload. Demonstrates the SHA-256 Avalanche Effect (changing 1 byte flips ~50% of the output bits) and updates the evidence status to `TAMPERED`.
- **Scenario B (Unauthorized Custody Transfer)**: Attempt an unauthorized custody transfer (e.g. Citizen attempting to deliver evidence directly to Court, bypassing Police). Displays the Smart Contract rejection trace and logs a security audit warning.
- **Scenario C (Blockchain Block Modification)**: Maliciously modifies transaction records inside a block without re-mining. Demonstrates how hash pointers break and triggers cascade failure alerts across all downstream blocks.
- **Scenario D (Duplicate Evidence Submission)**: Attempts to submit an identical evidence hash under another case name. Triggers Smart Contract Rule 103 (Anti-Collision Invariant).
- **1-Click Reset**: Restores the database, demonstration blockchain, and authentic test files to their baseline verified state.

### 5.8 Investigation Case Management
- Organizes evidence by cybercrime case (e.g. `CASE-2026-0891`: Ransomware & Exfiltration, `CASE-2026-0412`: Wire Fraud).
- Allows creating new cases with lead investigators and case scopes.
- Interactive Case Dossier modal with full evidence catalogs.

### 5.9 Report Generation & Printable PDF Export
- Generates an official, court-ready **Forensic Investigation Report** (`/report/case/<case_id>`).
- Includes:
  - Case metadata and lead investigator details.
  - ISO/IEC 27037 Blockchain Cryptographic Integrity Certificate.
  - Complete digital evidence catalog with SHA-256 digests and block heights.
  - Chronological Chain of Custody audit logs.
  - Legal disclaimer and official signature blocks.
- Fully formatted for printing or "Save as PDF" via `@media print`.

---

## 6. Test Suite & Verification Results

The application includes 15 automated unit and integration tests:
- `tests/test_blockchain.py`:
  - `test_genesis_block`: Verifies Block #0 index, previous hash of 64 zeros, and PoW difficulty.
  - `test_add_blocks`: Verifies sequential block addition, hash pointer linking, and mining.
  - `test_merkle_root_calculation`: Verifies Merkle tree sensitivity to transaction edits.
  - `test_tampering_detection`: Verifies tamper detection and invalid block identification.
- `tests/test_smart_contract.py`:
  - `test_valid_registration`: Verifies valid evidence registration approval.
  - `test_unauthorized_submitter_role`: Rejects Court role from manufacturing evidence.
  - `test_duplicate_hash_rejection`: Enforces uniqueness of evidence hashes.
  - `test_custody_transfer_authorized_pathway`: Validates lawful role transfers.
  - `test_custody_transfer_unauthorized_sender`: Rejects transfer by non-custodian.
  - `test_custody_transfer_hash_mismatch`: Halts transfer if file is tampered at handoff.
- `tests/test_api.py`:
  - `test_dashboard_stats`: Validates live API counts and blockchain status.
  - `test_role_switch`: Tests dynamic role switching endpoint.
  - `test_evidence_registration_flow`: Tests multipart upload, hash generation, and block creation.
  - `test_evidence_verification`: Tests verification API match logic.
  - `test_attack_lab_scenarios`: Tests file tampering, unauthorized transfer, block alteration, and reset.

**Test Run Output:**
```
Ran 15 tests in 1.582s
OK
```

---

## 7. Limitations & Future Scope

1. **Simulated Proof-of-Work Difficulty**: Set to difficulty 2 (leading zeros) for instantaneous web responsiveness (~10-50ms). In production, difficulty would be dynamically adjusted.
2. **Local Single-Node Simulation**: Runs as a single simulated node with database persistence. In an enterprise system, blocks would be gossiped across decentralized peer-to-peer nodes (e.g. Police Department, State Lab, Court Repository).
3. **Hardware-Level Security**: Does not interface with hardware write-blockers or Trusted Platform Modules (TPM), which would be used in actual physical crime scene acquisition.
4. **Authentication**: Uses role simulation for academic demonstration rather than production OAuth/JWT login.

---

## 8. College Demonstration Walkthrough Script

When presenting this project to your college professors or evaluators, follow this recommended 5-minute walkthrough:

1. **Introduction (1 min)**:
   - Introduce the project: *"TraceProof demonstrates how blockchain and SHA-256 cryptographic hashing guarantee digital evidence integrity and maintain an unbroken chain of custody in cyber investigations."*
   - Show the **Dashboard**: Highlight the live blocks, verified evidence count, and network health pill.
2. **Evidence Registration & Blockchain Mining (1 min)**:
   - Navigate to **Evidence Registry**.
   - Upload a test file (e.g. a memory dump or document). Point out the live client-side SHA-256 calculation.
   - Click *Mine Block*. Show how the file is stored off-chain while its SHA-256 digest is permanently committed to a new block.
3. **Blockchain Visualizer (1 min)**:
   - Navigate to **Blockchain Explorer**.
   - Show the interconnected cards: point out how each block links to the `previous_hash` of the earlier block.
   - Click *Scan Chain Integrity* to demonstrate that the chain is 100% valid.
4. **Chain of Custody Handover (1 min)**:
   - Navigate to **Chain of Custody**.
   - Select an evidence file. Show the statutory transfer timeline from Citizen ➔ Police ➔ Investigator ➔ Lab.
   - Demonstrate a custody handover to Dr. Sarah Chen at the Forensic Lab. Explain how the Smart Contract verifies role permissions before committing.
5. **Attack Simulation Lab & Tamper Detection (1 min)**:
   - Navigate to **Attack Simulation Lab**.
   - Run **Scenario A (Evidence Tampering)**: Inject a malicious byte into an evidence file. Show the resulting SHA-256 hash change and the Avalanche Effect.
   - Navigate to **Evidence Verifier** and test the file: Show the **TAMPERED** alert with the side-by-side character diff.
   - Run **Scenario C (Block Modification)**: Corrupt Block #2. Show how downstream hash pointers break.
   - Click **Reset Demo Data** to restore the pristine state.
6. **Report Generation (30 sec)**:
   - Open **Case Dossiers** and click **PDF Report**.
   - Display the official court-ready report with blockchain verification seals and signature blocks.
