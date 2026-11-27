"""AI-assisted forensic evidence classification service (TF-IDF + LogisticRegression)."""

from __future__ import annotations

import logging
import os
import pickle
from typing import Dict, List, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from config import settings

logger = logging.getLogger(__name__)

CATEGORIES = [
    "financial_fraud",
    "phishing",
    "identity_theft",
    "unauthorized_access",
    "general_document",
]

MODEL_VERSION = "tfidf-logreg-v1.0"


def _default_synthetic_corpus() -> Tuple[List[str], List[str]]:
    """Generate a built-in synthetic training corpus so the classifier works out-of-the-box."""
    templates = {
        "financial_fraud": [
            "Suspicious wire transfer of $48,500 initiated to offshore shell account without dual authorization.",
            "Unauthorized ACH debit transaction flagged by banking fraud monitoring system on checking account.",
            "Credit card skimming anomaly detected across multiple ATM terminals with duplicate BIN patterns.",
            "Money laundering alert: structured cash deposits below reporting threshold across five branches.",
            "Forged commercial invoice and altered SWIFT payment instruction discovered in accounting audit.",
            "Fraudulent loan application using inflated revenue statements and fabricated bank statements.",
            "Embezzlement trail showing ghost vendor payments routed to employee-controlled bank account.",
            "Cryptocurrency mixer transaction linked to compromised corporate treasury wallet.",
            "Chargeback spike and stolen payment card testing observed on e-commerce merchant gateway.",
            "Unauthorized online banking session transferred funds immediately after SIM-swap event.",
        ],
        "phishing": [
            "Urgent action required: verify your corporate webmail password immediately or account will be suspended.",
            "Spoofed banking email containing lookalike login URL and harvested credential form submission.",
            "Spear-phishing attachment invoice.pdf.exe delivered from compromised external vendor domain.",
            "SPF and DKIM authentication failed on email claiming to be from IT helpdesk requesting MFA token.",
            "Malicious HTML redirect link embedded in fake parcel delivery notification SMS and email.",
            "Credential harvesting landing page hosted on newly registered typosquatted domain.",
            "Executive impersonation BEC email requesting urgent confidential wire transfer to new supplier.",
            "Phishing kit log showing captured usernames, passwords, and session cookies from victims.",
            "Deceptive password reset notification urging user to click embedded shortened hyperlink.",
            "Fake DocuSign notification leading to Microsoft 365 OAuth consent phishing page.",
        ],
        "identity_theft": [
            "Stolen Social Security numbers, passport scans, and driver license images found in archive.",
            "Fraudulent identity documents fabricated using victim date of birth and synthetic address.",
            "Unauthorized credit bureau inquiry and new credit line opened using compromised PII.",
            "Dump of personally identifiable information including Aadhaar, PAN, and bank details.",
            "Account takeover via forged government ID submitted to telecommunications provider.",
            "Synthetic identity profile combining real national ID number with fabricated name and photo.",
            "Exposed HR spreadsheet containing employee tax records, home addresses, and salary data.",
            "Dark web paste containing stolen customer identity records and medical insurance numbers.",
            "Forged utility bill and notarized affidavit used to bypass KYC identity verification.",
            "Unauthorized passport renewal attempt flagged by biometric facial mismatch.",
        ],
        "unauthorized_access": [
            "Brute force SSH login attempts detected from external IP 185.220.101.45 against production server.",
            "Privilege escalation exploit executed followed by unauthorized sudoers file modification.",
            "After-hours VPN login from anomalous geolocation accessing restricted source code repository.",
            "SQL injection payload extracted customer table records via vulnerable web application endpoint.",
            "Unauthorized RDP session established using compromised service account credentials.",
            "Firewall log shows port scanning and lateral movement across internal database subnet.",
            "Malicious PowerShell encoded command spawned by web server process for reverse shell.",
            "Exfiltration of 12 GB encrypted archive to external cloud storage outside business hours.",
            "Disabled audit logging and cleared Windows Security event log ID 1102 detected.",
            "Unauthorized API key usage querying sensitive endpoints from unrecognized ASN.",
        ],
        "general_document": [
            "Quarterly financial performance summary and board meeting minutes for Q3 operations.",
            "Standard operating procedure for employee onboarding and office badge issuance.",
            "Annual IT infrastructure maintenance schedule and hardware inventory list.",
            "Project status update detailing sprint milestones, deliverables, and team assignments.",
            "Vendor service level agreement renewal contract for cloud hosting services.",
            "University research seminar announcement and faculty publication guidelines.",
            "Internal newsletter covering upcoming holiday schedule and wellness program.",
            "Software architecture documentation describing REST API endpoints and database schema.",
            "Travel expense reimbursement policy and approved per-diem rates for staff.",
            "Facility safety inspection checklist and fire drill compliance report.",
        ],
    }

    texts: List[str] = []
    labels: List[str] = []
    for category, samples in templates.items():
        for i in range(5):
            for s in samples:
                texts.append(f"{s} [ref-{category[:4]}-{i}]")
                labels.append(category)
    return texts, labels


class EvidenceClassifier:
    """TF-IDF + Logistic Regression classifier for forensic evidence triage."""

    def __init__(self, model_dir: str | None = None) -> None:
        self.model_dir = model_dir or settings.MODEL_PATH
        self.model_file = os.path.join(self.model_dir, "evidence_classifier.pkl")
        self.pipeline: Pipeline | None = None
        self.version = MODEL_VERSION
        self._ensure_loaded()

    def _ensure_loaded(self) -> None:
        if os.path.exists(self.model_file):
            try:
                self.load_model(self.model_file)
                return
            except Exception as exc:
                logger.warning("Failed to load classifier from %s: %s", self.model_file, exc)

        texts, labels = _default_synthetic_corpus()
        self.train(texts, labels)
        try:
            os.makedirs(self.model_dir, exist_ok=True)
            self.save_model(self.model_file)
        except Exception as exc:
            logger.warning("Could not persist default classifier: %s", exc)

    def train(self, texts: List[str], labels: List[str]) -> None:
        """Train the TF-IDF + LogisticRegression pipeline."""
        self.pipeline = Pipeline(
            [
                ("tfidf", TfidfVectorizer(max_features=5000, ngram_range=(1, 2), stop_words="english")),
                ("clf", LogisticRegression(max_iter=1000, C=1.0, random_state=42)),
            ]
        )
        self.pipeline.fit(texts, labels)
        logger.info("Trained EvidenceClassifier on %d documents.", len(texts))

    def extract_keywords(self, text: str, top_n: int = 10) -> List[str]:
        """Extract top-N weighted TF-IDF terms from the given text."""
        if not self.pipeline or not text.strip():
            return []
        vectorizer: TfidfVectorizer = self.pipeline.named_steps["tfidf"]
        vec = vectorizer.transform([text])
        feature_names = vectorizer.get_feature_names_out()
        scores = vec.toarray()[0]
        top_indices = np.argsort(scores)[::-1][:top_n]
        return [str(feature_names[i]) for i in top_indices if scores[i] > 0]

    def predict(self, text: str) -> Dict[str, object]:
        """Classify extracted evidence text and return category, confidence, and keywords."""
        if not text or not text.strip():
            return {
                "predicted_category": "general_document",
                "confidence": 0.5,
                "model_version": self.version,
                "keywords": [],
            }
        assert self.pipeline is not None
        probs = self.pipeline.predict_proba([text])[0]
        classes = self.pipeline.classes_
        best_idx = int(np.argmax(probs))
        return {
            "predicted_category": str(classes[best_idx]),
            "confidence": round(float(probs[best_idx]), 4),
            "model_version": self.version,
            "keywords": self.extract_keywords(text, top_n=8),
        }

    def save_model(self, path: str) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump(self.pipeline, f)

    def load_model(self, path: str) -> None:
        with open(path, "rb") as f:
            loaded = pickle.load(f)
        if isinstance(loaded, dict) and "pipeline" in loaded:
            self.pipeline = loaded["pipeline"]
        else:
            self.pipeline = loaded


_classifier_instance: EvidenceClassifier | None = None


def get_classifier() -> EvidenceClassifier:
    """Return singleton EvidenceClassifier instance."""
    global _classifier_instance
    if _classifier_instance is None:
        _classifier_instance = EvidenceClassifier()
    return _classifier_instance


def classify_evidence(text: str) -> Dict[str, object]:
    """Convenience wrapper to classify evidence text."""
    return get_classifier().predict(text)
