#!/usr/bin/env python3
"""Generate ~800 synthetic forensic evidence records and query relevance judgments."""

from __future__ import annotations

import csv
import hashlib
import os
import random
from datetime import datetime, timedelta

random.seed(42)

CATEGORY_COUNTS = {
    "financial_fraud": 200,
    "phishing": 150,
    "identity_theft": 150,
    "unauthorized_access": 150,
    "general_document": 150,
}

CASE_MAP = {
    "financial_fraud": "CASE001",
    "identity_theft": "CASE002",
    "phishing": "CASE003",
    "unauthorized_access": "CASE004",
    "general_document": "CASE001",
}

FILE_EXTS = {
    "financial_fraud": ["pdf", "csv", "txt"],
    "phishing": ["eml", "txt", "pdf"],
    "identity_theft": ["pdf", "json", "txt"],
    "unauthorized_access": ["log", "csv", "json"],
    "general_document": ["pdf", "docx", "txt"],
}

TEMPLATES = {
    "financial_fraud": [
        "Suspicious wire transfer of ${amt} from account ACCT-{acct} to offshore beneficiary {entity} flagged by AML monitoring.",
        "Unauthorized ACH debit of ${amt} detected on corporate treasury account ACCT-{acct} from IP {ip}.",
        "Forged commercial invoice INV-{num} totaling ${amt} submitted by shell vendor {entity} for duplicate payment.",
        "Structured cash deposits totaling ${amt} across multiple branches linked to customer {entity}.",
        "Credit card BIN attack and fraudulent chargebacks totaling ${amt} recorded on merchant gateway.",
    ],
    "phishing": [
        "Urgent security alert email from spoofed domain {domain} requesting victim to verify banking credentials via HTTPS link.",
        "Spear-phishing email with malicious attachment invoice_{num}.pdf.exe targeting finance officer {entity}.",
        "SPF and DKIM validation failed on message from {domain} impersonating IT helpdesk for MFA token reset.",
        "BEC executive impersonation email requesting urgent confidential transfer to new supplier {entity}.",
        "Credential harvesting kit log from {domain} capturing 42 corporate webmail session cookies.",
    ],
    "identity_theft": [
        "Compromised PII archive containing SSN, passport scan, and driver license records for {entity}.",
        "Fraudulent KYC submission using forged government ID and synthetic address for account ACCT-{acct}.",
        "Unauthorized credit bureau inquiry and new loan opened under victim {entity} without consent.",
        "Exposed HR spreadsheet containing tax identifiers, home addresses, and salary records for {num} employees.",
        "Biometric and document mismatch flagged during online passport renewal for {entity}.",
    ],
    "unauthorized_access": [
        "Brute force SSH authentication failures (412 attempts) from external IP {ip} against host srv-prod-{num}.",
        "Privilege escalation exploit executed by user {entity} followed by unauthorized sudoers modification.",
        "After-hours VPN session from anomalous geolocation ({ip}) exfiltrating 8.4 GB archive from repository.",
        "SQL injection payload detected on /api/customers endpoint originating from {ip}.",
        "Cleared Windows Security event log ID 1102 and disabled audit daemon on workstation WS-{num}.",
    ],
    "general_document": [
        "Quarterly operational review and board meeting minutes for Q3 {year} approved by {entity}.",
        "Standard operating procedure SOP-{num} for employee onboarding and physical badge issuance.",
        "Annual IT infrastructure maintenance schedule and server hardware inventory for {year}.",
        "Vendor SLA renewal agreement with {entity} covering cloud backup retention and uptime.",
        "University research seminar schedule and cybersecurity workshop syllabus for {year}.",
    ],
}

KEYWORDS = {
    "financial_fraud": "wire transfer, AML, fraudulent, account, transaction",
    "phishing": "phishing, spoofed, SPF, credential, hyperlink",
    "identity_theft": "PII, identity, forged, KYC, SSN",
    "unauthorized_access": "SSH, brute force, privilege escalation, exfiltration, IP",
    "general_document": "minutes, SOP, schedule, policy, agreement",
}

ENTITIES = ["Apex Holdings", "NorthStar Corp", "Vega Logistics", "A. Sharma", "R. Patel", "M. Verma", "K. Nair"]
DOMAINS = ["secure-bank-verify.com", "micros0ft-login.net", "mail-helpdesk-auth.org", "docusign-alert.info"]


def main() -> None:
    out_dir = os.path.join(os.path.dirname(__file__), "ground_truth")
    os.makedirs(out_dir, exist_ok=True)
    corpus_path = os.path.join(out_dir, "sample_corpus.csv")
    rel_path = os.path.join(out_dir, "relevance_judgments.csv")

    base_time = datetime(2026, 1, 1, 9, 0, 0)
    rows = []
    ev_num = 1

    for category, count in CATEGORY_COUNTS.items():
        for i in range(count):
            ev_id = f"EVD{ev_num:04d}"
            case_id = CASE_MAP[category]
            ext = random.choice(FILE_EXTS[category])
            fname = f"{category}_{i+1:03d}.{ext}"
            tmpl = random.choice(TEMPLATES[category])
            text = tmpl.format(
                amt=random.randint(1500, 95000),
                acct=random.randint(100000, 999999),
                entity=random.choice(ENTITIES),
                ip=f"185.{random.randint(10, 250)}.{random.randint(1, 254)}.{random.randint(2, 250)}",
                num=random.randint(100, 999),
                domain=random.choice(DOMAINS),
                year=2026,
            )
            ts = (base_time + timedelta(hours=ev_num * 2)).isoformat()
            sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
            rows.append(
                {
                    "evidence_id": ev_id,
                    "case_id": case_id,
                    "file_name": fname,
                    "evidence_type": ext,
                    "actual_category": category,
                    "relevant_keywords": KEYWORDS[category],
                    "document_text": text,
                    "acquisition_timestamp": ts,
                    "expected_sha256": sha,
                }
            )
            ev_num += 1

    with open(corpus_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    queries = [
        ("Q01", "suspicious financial wire transfers and unauthorized banking activity", "financial_fraud"),
        ("Q02", "forged commercial invoices and shell vendor payments", "financial_fraud"),
        ("Q03", "phishing emails with spoofed domains and credential harvesting", "phishing"),
        ("Q04", "spear phishing attachments targeting finance officers", "phishing"),
        ("Q05", "stolen personal identity documents and forged KYC records", "identity_theft"),
        ("Q06", "compromised SSN and exposed employee PII spreadsheets", "identity_theft"),
        ("Q07", "unauthorized SSH brute force login attempts from external IP", "unauthorized_access"),
        ("Q08", "privilege escalation and after-hours data exfiltration", "unauthorized_access"),
        ("Q09", "quarterly board meeting minutes and operational procedures", "general_document"),
        ("Q10", "IT infrastructure maintenance and vendor SLA agreements", "general_document"),
    ]

    rel_rows = []
    for qid, qtext, cat in queries:
        matching = [r for r in rows if r["actual_category"] == cat][:10]
        for r in matching:
            rel_rows.append(
                {
                    "query_id": qid,
                    "query_text": qtext,
                    "evidence_id": r["evidence_id"],
                    "relevance_score": random.choice([2, 3]),
                }
            )

    with open(rel_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["query_id", "query_text", "evidence_id", "relevance_score"])
        writer.writeheader()
        writer.writerows(rel_rows)

    print(f"[+] Generated {len(rows)} synthetic evidence records -> {corpus_path}")
    print(f"[+] Generated {len(rel_rows)} relevance judgments -> {rel_path}")


if __name__ == "__main__":
    main()
