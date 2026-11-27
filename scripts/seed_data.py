#!/usr/bin/env python3
"""
SAFER - Sample Data Seeding Script
====================================
Populates the database with sample forensic cases and assignments
for development, testing, and demonstration purposes.

Usage:
    python scripts/seed_data.py

Prerequisites:
    Run scripts/init_db.py first to create tables and default users.
"""

import os
import sys
import uuid
from datetime import datetime, timedelta

try:
    import psycopg2
    from psycopg2.extras import Json
except ImportError:
    print("ERROR: psycopg2 is not installed. Run: pip install psycopg2-binary")
    sys.exit(1)


# ── Configuration ───────────────────────────────────────────────────────────

DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")
DB_NAME = os.getenv("POSTGRES_DB", "safer_db")
DB_USER = os.getenv("POSTGRES_USER", "safer")
DB_PASS = os.getenv("POSTGRES_PASSWORD", "safer_password")


def get_connection():
    """Create and return a database connection."""
    print(f"[*] Connecting to PostgreSQL at {DB_HOST}:{DB_PORT}/{DB_NAME}...")
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASS,
    )
    conn.autocommit = False
    return conn


# ── Sample Cases ────────────────────────────────────────────────────────────

SAMPLE_CASES = [
    {
        "case_number": "CASE-2024-001",
        "title": "Corporate Network Intrusion – Acme Corp",
        "description": (
            "Investigation into unauthorized access to Acme Corporation's internal "
            "network. Suspicious outbound traffic detected by IDS on 2024-01-15. "
            "Potential data exfiltration of customer PII and financial records. "
            "Multiple compromised endpoints identified across three departments."
        ),
        "status": "active",
        "priority": "critical",
        "category": "network-intrusion",
    },
    {
        "case_number": "CASE-2024-002",
        "title": "Ransomware Attack – City Hospital System",
        "description": (
            "Ransomware infection affecting City Hospital's electronic health record "
            "system. LockBit 3.0 variant identified. 47 workstations and 3 file "
            "servers encrypted. Ransom demand of 15 BTC received. Backup systems "
            "partially affected. Patient data integrity assessment required."
        ),
        "status": "active",
        "priority": "critical",
        "category": "ransomware",
    },
    {
        "case_number": "CASE-2024-003",
        "title": "Financial Fraud Investigation – Digital Payments",
        "description": (
            "Investigation of fraudulent transactions through a compromised payment "
            "gateway. Approximately ₹2.3 crore siphoned through 847 micro-transactions "
            "over a 6-week period. Suspected insider involvement. Transaction logs, "
            "API access records, and employee activity data under review."
        ),
        "status": "open",
        "priority": "high",
        "category": "financial-fraud",
    },
    {
        "case_number": "CASE-2024-004",
        "title": "Intellectual Property Theft – R&D Division",
        "description": (
            "Suspected theft of proprietary research data from BioGen Labs R&D "
            "division. Former employee's workstation shows evidence of large-scale "
            "data transfer to external USB devices and cloud storage services in "
            "the two weeks before resignation. Trade secret protection review initiated."
        ),
        "status": "open",
        "priority": "high",
        "category": "intellectual-property",
    },
]


# ── Seed Functions ──────────────────────────────────────────────────────────

def get_user_ids(cursor):
    """Retrieve existing user IDs by username."""
    cursor.execute("SELECT id, username FROM users ORDER BY username")
    rows = cursor.fetchall()
    return {row[1]: row[0] for row in rows}


def seed_cases(cursor, user_ids):
    """Insert sample cases into the database."""
    admin_id = user_ids.get("admin")
    if not admin_id:
        print("  [!] Admin user not found. Run init_db.py first.")
        return []

    created_cases = []
    base_date = datetime.utcnow() - timedelta(days=30)

    for i, case_data in enumerate(SAMPLE_CASES):
        # Check if case already exists
        cursor.execute(
            "SELECT id FROM cases WHERE case_number = %s",
            (case_data["case_number"],),
        )
        existing = cursor.fetchone()
        if existing:
            print(f"  [~] Case '{case_data['case_number']}' already exists – skipping.")
            created_cases.append(existing[0])
            continue

        case_id = str(uuid.uuid4())
        created_at = base_date + timedelta(days=i * 3)

        cursor.execute(
            """
            INSERT INTO cases (id, case_number, title, description, status, priority,
                               category, created_by, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                case_id,
                case_data["case_number"],
                case_data["title"],
                case_data["description"],
                case_data["status"],
                case_data["priority"],
                case_data["category"],
                admin_id,
                created_at,
                datetime.utcnow(),
            ),
        )
        result = cursor.fetchone()
        created_cases.append(result[0])
        print(f"  [+] Created case: {case_data['case_number']} – {case_data['title']}")

    return created_cases


def seed_assignments(cursor, case_ids, user_ids):
    """Create case assignments for investigators."""
    admin_id = user_ids.get("admin")
    inv1_id = user_ids.get("investigator1")
    inv2_id = user_ids.get("investigator2")
    analyst_id = user_ids.get("analyst1")

    # Assignment plan: which user gets which cases
    assignment_plan = []

    if inv1_id and len(case_ids) >= 1:
        assignment_plan.append((case_ids[0], inv1_id, "lead_investigator"))
    if inv2_id and len(case_ids) >= 1:
        assignment_plan.append((case_ids[0], inv2_id, "investigator"))
    if inv1_id and len(case_ids) >= 2:
        assignment_plan.append((case_ids[1], inv1_id, "investigator"))
    if inv2_id and len(case_ids) >= 2:
        assignment_plan.append((case_ids[1], inv2_id, "lead_investigator"))
    if analyst_id and len(case_ids) >= 2:
        assignment_plan.append((case_ids[1], analyst_id, "analyst"))
    if inv1_id and len(case_ids) >= 3:
        assignment_plan.append((case_ids[2], inv1_id, "lead_investigator"))
    if analyst_id and len(case_ids) >= 3:
        assignment_plan.append((case_ids[2], analyst_id, "analyst"))
    if inv2_id and len(case_ids) >= 4:
        assignment_plan.append((case_ids[3], inv2_id, "lead_investigator"))

    created = 0
    for case_id, user_id, role in assignment_plan:
        cursor.execute(
            "SELECT id FROM case_assignments WHERE case_id = %s AND user_id = %s",
            (str(case_id), str(user_id)),
        )
        if cursor.fetchone():
            continue

        cursor.execute(
            """
            INSERT INTO case_assignments (case_id, user_id, role, assigned_by, assigned_at)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (str(case_id), str(user_id), role, str(admin_id), datetime.utcnow()),
        )
        created += 1

    print(f"  [+] Created {created} case assignment(s).")
    return created


def seed_audit_entries(cursor, case_ids, user_ids):
    """Create sample audit log entries for realism."""
    admin_id = user_ids.get("admin")
    if not admin_id or not case_ids:
        return

    actions = [
        ("case.created", "case", "Created new forensic case"),
        ("user.login", "user", "User logged in successfully"),
        ("case.viewed", "case", "Case details viewed"),
        ("evidence.uploaded", "evidence", "New evidence file uploaded"),
    ]

    created = 0
    for case_id in case_ids[:2]:
        for action, resource_type, detail in actions:
            cursor.execute(
                """
                INSERT INTO audit_log (user_id, action, resource_type, resource_id,
                                       details, ip_address, timestamp)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    str(admin_id),
                    action,
                    resource_type,
                    str(case_id),
                    Json({"message": detail}),
                    "127.0.0.1",
                    datetime.utcnow() - timedelta(hours=created),
                ),
            )
            created += 1

    print(f"  [+] Created {created} audit log entries.")


# ── Main ────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  SAFER – Sample Data Seeding")
    print("=" * 60)
    print()

    conn = get_connection()
    cursor = conn.cursor()

    try:
        # Fetch existing users
        print("[1/4] Loading existing users...")
        user_ids = get_user_ids(cursor)
        if not user_ids:
            print("  [!] No users found. Run init_db.py first.")
            sys.exit(1)
        print(f"  [✓] Found {len(user_ids)} user(s): {', '.join(user_ids.keys())}\n")

        # Create cases
        print("[2/4] Seeding sample cases...")
        case_ids = seed_cases(cursor, user_ids)
        conn.commit()
        print(f"  [✓] {len(case_ids)} case(s) ready.\n")

        # Create assignments
        print("[3/4] Creating case assignments...")
        seed_assignments(cursor, case_ids, user_ids)
        conn.commit()
        print()

        # Create audit entries
        print("[4/4] Creating audit log entries...")
        seed_audit_entries(cursor, case_ids, user_ids)
        conn.commit()
        print()

        print("=" * 60)
        print("  Sample data seeding complete!")
        print("=" * 60)
        print()
        print("  Seeded data summary:")
        print(f"    Cases        : {len(SAMPLE_CASES)}")
        print(f"    Assignments  : linked across investigators")
        print(f"    Audit logs   : sample entries created")
        print()

    except Exception as e:
        conn.rollback()
        print(f"\n[ERROR] Seeding failed: {e}")
        sys.exit(1)
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    main()
