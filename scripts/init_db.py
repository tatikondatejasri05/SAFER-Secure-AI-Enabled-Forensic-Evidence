#!/usr/bin/env python3
"""
SAFER - Database Initialization Script
=======================================
Creates all database tables and seeds initial admin/investigator accounts.

Usage:
    python scripts/init_db.py

Environment:
    DATABASE_URL  – PostgreSQL connection string (defaults to local Docker setup)
"""

import os
import sys
import hashlib
import secrets
from datetime import datetime

try:
    import psycopg2
    from psycopg2.extras import execute_values
except ImportError:
    print("ERROR: psycopg2 is not installed. Run: pip install psycopg2-binary")
    sys.exit(1)

# ── Configuration ───────────────────────────────────────────────────────────

DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")
DB_NAME = os.getenv("POSTGRES_DB", "safer_db")
DB_USER = os.getenv("POSTGRES_USER", "safer")
DB_PASS = os.getenv("POSTGRES_PASSWORD", "safer_password")


# ── Helpers ─────────────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    """Hash a password using bcrypt (via passlib) to match the FastAPI auth router."""
    try:
        from passlib.context import CryptContext
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        return pwd_context.hash(password)
    except ImportError:
        salt = secrets.token_hex(16)
        hashed = hashlib.sha256(f"{salt}{password}".encode()).hexdigest()
        return f"{salt}:{hashed}"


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


# ── Schema DDL ──────────────────────────────────────────────────────────────

SCHEMA_SQL = """
-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ============================================================
-- Users table
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username        VARCHAR(50)  UNIQUE NOT NULL,
    email           VARCHAR(255) UNIQUE NOT NULL,
    hashed_password TEXT NOT NULL,
    full_name       VARCHAR(255) NOT NULL,
    role            VARCHAR(20)  NOT NULL DEFAULT 'investigator'
                        CHECK (role IN ('admin', 'investigator', 'analyst', 'viewer')),
    badge_number    VARCHAR(50),
    department      VARCHAR(100),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- Cases table
-- ============================================================
CREATE TABLE IF NOT EXISTS cases (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_number     VARCHAR(50)  UNIQUE NOT NULL,
    title           VARCHAR(255) NOT NULL,
    description     TEXT,
    status          VARCHAR(20)  NOT NULL DEFAULT 'open'
                        CHECK (status IN ('open', 'active', 'closed', 'archived')),
    priority        VARCHAR(10)  NOT NULL DEFAULT 'medium'
                        CHECK (priority IN ('low', 'medium', 'high', 'critical')),
    category        VARCHAR(50),
    created_by      UUID REFERENCES users(id),
    assigned_to     UUID REFERENCES users(id),
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    closed_at       TIMESTAMP WITH TIME ZONE
);

-- ============================================================
-- Evidence table
-- ============================================================
CREATE TABLE IF NOT EXISTS evidence (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id         UUID NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    evidence_number VARCHAR(50)  UNIQUE NOT NULL,
    title           VARCHAR(255) NOT NULL,
    description     TEXT,
    file_path       TEXT,
    file_name       VARCHAR(255),
    file_size       BIGINT,
    file_hash_md5   VARCHAR(32),
    file_hash_sha256 VARCHAR(64),
    mime_type       VARCHAR(100),
    evidence_type   VARCHAR(50)  NOT NULL DEFAULT 'digital'
                        CHECK (evidence_type IN ('digital', 'physical', 'document', 'image', 'video', 'audio', 'network', 'memory', 'disk')),
    status          VARCHAR(20)  NOT NULL DEFAULT 'submitted'
                        CHECK (status IN ('submitted', 'processing', 'analyzed', 'verified', 'rejected')),
    encryption_key_id VARCHAR(255),
    is_encrypted    BOOLEAN NOT NULL DEFAULT FALSE,
    uploaded_by     UUID REFERENCES users(id),
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- Chain of Custody table
-- ============================================================
CREATE TABLE IF NOT EXISTS chain_of_custody (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    evidence_id     UUID NOT NULL REFERENCES evidence(id) ON DELETE CASCADE,
    action          VARCHAR(50) NOT NULL
                        CHECK (action IN ('created', 'accessed', 'transferred', 'analyzed', 'exported', 'modified', 'verified', 'sealed')),
    performed_by    UUID NOT NULL REFERENCES users(id),
    description     TEXT,
    ip_address      VARCHAR(45),
    user_agent      TEXT,
    metadata        JSONB DEFAULT '{}',
    timestamp       TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- Analysis Results table
-- ============================================================
CREATE TABLE IF NOT EXISTS analysis_results (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    evidence_id     UUID NOT NULL REFERENCES evidence(id) ON DELETE CASCADE,
    analysis_type   VARCHAR(50) NOT NULL
                        CHECK (analysis_type IN ('hash_verification', 'metadata_extraction', 'ai_classification', 'anomaly_detection', 'similarity_search', 'nlp_analysis', 'timeline_analysis')),
    status          VARCHAR(20) NOT NULL DEFAULT 'pending'
                        CHECK (status IN ('pending', 'running', 'completed', 'failed')),
    results         JSONB DEFAULT '{}',
    confidence      FLOAT,
    model_version   VARCHAR(50),
    processing_time FLOAT,
    performed_by    UUID REFERENCES users(id),
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at    TIMESTAMP WITH TIME ZONE
);

-- ============================================================
-- Audit Log table
-- ============================================================
CREATE TABLE IF NOT EXISTS audit_log (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID REFERENCES users(id),
    action          VARCHAR(100) NOT NULL,
    resource_type   VARCHAR(50),
    resource_id     UUID,
    details         JSONB DEFAULT '{}',
    ip_address      VARCHAR(45),
    user_agent      TEXT,
    timestamp       TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- Case Assignments table
-- ============================================================
CREATE TABLE IF NOT EXISTS case_assignments (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id         UUID NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role            VARCHAR(50) NOT NULL DEFAULT 'investigator',
    assigned_at     TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    assigned_by     UUID REFERENCES users(id),
    UNIQUE(case_id, user_id)
);

-- ============================================================
-- Tags table
-- ============================================================
CREATE TABLE IF NOT EXISTS tags (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name            VARCHAR(50)  UNIQUE NOT NULL,
    color           VARCHAR(7)   DEFAULT '#607d8b',
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ============================================================
-- Evidence Tags (many-to-many)
-- ============================================================
CREATE TABLE IF NOT EXISTS evidence_tags (
    evidence_id     UUID NOT NULL REFERENCES evidence(id) ON DELETE CASCADE,
    tag_id          UUID NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (evidence_id, tag_id)
);

-- ============================================================
-- Indexes for performance
-- ============================================================
CREATE INDEX IF NOT EXISTS idx_cases_status        ON cases(status);
CREATE INDEX IF NOT EXISTS idx_cases_created_by    ON cases(created_by);
CREATE INDEX IF NOT EXISTS idx_evidence_case_id    ON evidence(case_id);
CREATE INDEX IF NOT EXISTS idx_evidence_status     ON evidence(status);
CREATE INDEX IF NOT EXISTS idx_coc_evidence_id     ON chain_of_custody(evidence_id);
CREATE INDEX IF NOT EXISTS idx_coc_timestamp       ON chain_of_custody(timestamp);
CREATE INDEX IF NOT EXISTS idx_analysis_evidence   ON analysis_results(evidence_id);
CREATE INDEX IF NOT EXISTS idx_audit_user_id       ON audit_log(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_timestamp     ON audit_log(timestamp);
CREATE INDEX IF NOT EXISTS idx_assignments_case    ON case_assignments(case_id);
CREATE INDEX IF NOT EXISTS idx_assignments_user    ON case_assignments(user_id);
"""


# ── Seed Data ───────────────────────────────────────────────────────────────

def seed_users(cursor):
    """Create default admin and sample investigator accounts."""
    now = datetime.utcnow()

    users = [
        {
            "username": "admin",
            "email": "admin@safer-forensics.local",
            "password": "admin123",
            "full_name": "System Administrator",
            "role": "admin",
            "badge_number": "ADM-001",
            "department": "IT Administration",
        },
        {
            "username": "investigator1",
            "email": "inv1@safer-forensics.local",
            "password": "invest123",
            "full_name": "Dr. Priya Sharma",
            "role": "investigator",
            "badge_number": "INV-101",
            "department": "Cyber Crime Unit",
        },
        {
            "username": "investigator2",
            "email": "inv2@safer-forensics.local",
            "password": "invest123",
            "full_name": "Rahul Verma",
            "role": "investigator",
            "badge_number": "INV-102",
            "department": "Digital Forensics Lab",
        },
        {
            "username": "analyst1",
            "email": "analyst1@safer-forensics.local",
            "password": "analyst123",
            "full_name": "Ananya Reddy",
            "role": "analyst",
            "badge_number": "ANL-201",
            "department": "AI & Analytics Division",
        },
    ]

    created = 0
    for u in users:
        cursor.execute("SELECT id FROM users WHERE username = %s", (u["username"],))
        if cursor.fetchone():
            print(f"  [~] User '{u['username']}' already exists – skipping.")
            continue

        hashed = hash_password(u["password"])
        cursor.execute(
            """
            INSERT INTO users (username, email, hashed_password, full_name, role,
                               badge_number, department, is_active, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, TRUE, %s, %s)
            """,
            (
                u["username"], u["email"], hashed, u["full_name"], u["role"],
                u["badge_number"], u["department"], now, now,
            ),
        )
        created += 1
        print(f"  [+] Created user '{u['username']}' (role: {u['role']})")

    return created


def seed_tags(cursor):
    """Create default evidence tags."""
    tags = [
        ("malware", "#f44336"),
        ("phishing", "#ff9800"),
        ("ransomware", "#e91e63"),
        ("data-breach", "#9c27b0"),
        ("network-intrusion", "#673ab7"),
        ("insider-threat", "#3f51b5"),
        ("financial-fraud", "#2196f3"),
        ("identity-theft", "#00bcd4"),
        ("child-exploitation", "#ff5722"),
        ("intellectual-property", "#4caf50"),
    ]

    created = 0
    for name, color in tags:
        cursor.execute("SELECT id FROM tags WHERE name = %s", (name,))
        if cursor.fetchone():
            continue
        cursor.execute(
            "INSERT INTO tags (name, color) VALUES (%s, %s)",
            (name, color),
        )
        created += 1

    if created:
        print(f"  [+] Created {created} default tags.")

    return created


# ── Main ────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  SAFER – Database Initialization")
    print("=" * 60)
    print()

    conn = get_connection()
    cursor = conn.cursor()

    try:
        # Create schema
        print("[1/3] Creating database schema...")
        cursor.execute(SCHEMA_SQL)
        conn.commit()
        print("  [✓] All tables and indexes created successfully.\n")

        # Seed users
        print("[2/3] Seeding default users...")
        user_count = seed_users(cursor)
        conn.commit()
        print(f"  [✓] {user_count} new user(s) created.\n")

        # Seed tags
        print("[3/3] Seeding default tags...")
        tag_count = seed_tags(cursor)
        conn.commit()
        print(f"  [✓] {tag_count} new tag(s) created.\n")

        print("=" * 60)
        print("  Database initialization complete!")
        print("=" * 60)
        print()
        print("  Default admin credentials:")
        print("    Username : admin")
        print("    Password : admin123")
        print()
        print("  ⚠  Change the admin password in production!")
        print()

    except Exception as e:
        conn.rollback()
        print(f"\n[ERROR] Database initialization failed: {e}")
        sys.exit(1)
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    main()
