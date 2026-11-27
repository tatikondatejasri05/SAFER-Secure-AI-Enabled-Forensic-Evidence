<p align="center">
  <img src="https://img.shields.io/badge/🔒-SAFER-1a237e?style=for-the-badge&labelColor=0d47a1" alt="SAFER" />
</p>

<h1 align="center">SAFER – Secure AI-Enabled Forensic Evidence Repository</h1>

<p align="center">
  <em>A comprehensive full-stack platform for secure forensic evidence management with AI-powered analysis capabilities</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=black" alt="React" />
  <img src="https://img.shields.io/badge/PostgreSQL-15-4169E1?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=flat-square" alt="License" />
  <img src="https://img.shields.io/badge/Status-Research%20Prototype-orange?style=flat-square" alt="Status" />
</p>

---

## 📋 About

**SAFER** (Secure AI-Enabled Forensic Evidence Repository) is a research-driven, full-stack digital forensic evidence management platform that integrates modern AI/ML techniques with industry-standard security practices. The system provides secure evidence storage, automated analysis, immutable chain-of-custody tracking, and intelligent evidence discovery through machine learning.

### Research Context

This project was developed as part of academic research at **SRM University-AP**, exploring how artificial intelligence can enhance digital forensic workflows while maintaining evidentiary integrity and legal admissibility standards.

| | |
|---|---|
| **Author** | Tejasri Tatikonda (AP24110010999) |
| **Advisor** | S. Gavaskar |
| **Institution** | SRM University-AP, Andhra Pradesh, India |
| **Domain** | Digital Forensics · AI/ML · Cybersecurity |

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        SAFER Platform                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │                   React Frontend (Port 3000)             │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────┐   │   │
│  │  │Dashboard │ │ Evidence │ │  Cases   │ │ Analytics │   │   │
│  │  │  Module  │ │  Viewer  │ │ Manager  │ │   Panel   │   │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └───────────┘   │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────┐   │   │
│  │  │ Upload   │ │ Timeline │ │ Similar  │ │   Audit   │   │   │
│  │  │  Portal  │ │  Viewer  │ │  Search  │ │   Logs    │   │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └───────────┘   │   │
│  └──────────────────────────┬───────────────────────────────┘   │
│                             │ REST API                          │
│  ┌──────────────────────────┴───────────────────────────────┐   │
│  │              FastAPI Backend (Port 8000)                  │   │
│  │  ┌────────────┐ ┌────────────┐ ┌──────────────────────┐  │   │
│  │  │  Auth &    │ │  Evidence  │ │  Chain of Custody    │  │   │
│  │  │  RBAC      │ │  Manager   │ │  Tracker             │  │   │
│  │  └────────────┘ └────────────┘ └──────────────────────┘  │   │
│  │  ┌────────────┐ ┌────────────┐ ┌──────────────────────┐  │   │
│  │  │ AES-256    │ │  FAISS     │ │  ML Pipeline         │  │   │
│  │  │ Encryption │ │  Search    │ │  (Classify/Anomaly)  │  │   │
│  │  └────────────┘ └────────────┘ └──────────────────────┘  │   │
│  └──────┬──────────────┬────────────────────┬───────────────┘   │
│         │              │                    │                   │
│  ┌──────┴──────┐ ┌─────┴──────┐  ┌─────────┴─────────┐        │
│  │ PostgreSQL  │ │   MinIO    │  │   FAISS Index      │        │
│  │   (5432)    │ │(9000/9001) │  │   + ML Models      │        │
│  └─────────────┘ └────────────┘  └───────────────────┘        │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## ✨ Key Features

SAFER is organized into **9 integrated modules**, each addressing a critical aspect of forensic evidence management:

| # | Module | Description |
|---|--------|-------------|
| 1 | **Secure Evidence Upload** | Drag-and-drop upload with client-side hashing, server-side AES-256-GCM encryption, and automatic metadata extraction |
| 2 | **Chain of Custody Tracking** | Immutable, timestamped audit trail for every evidence interaction — legally admissible logging |
| 3 | **AI Evidence Classification** | Automatic categorization of evidence files using trained ML models (Random Forest / Gradient Boosting) |
| 4 | **Hash Verification & Integrity** | MD5 + SHA-256 dual hashing with periodic re-verification to detect tampering |
| 5 | **FAISS Similarity Search** | Vector-based similarity search across evidence corpus for finding related artifacts |
| 6 | **Anomaly Detection** | Isolation Forest-based detection of unusual access patterns and suspicious activity |
| 7 | **NLP Evidence Analysis** | Natural language processing for extracting entities, keywords, and summaries from text evidence |
| 8 | **Timeline Reconstruction** | Automated chronological reconstruction of events from evidence metadata and logs |
| 9 | **Role-Based Access Control** | JWT authentication with granular RBAC (Admin, Investigator, Analyst, Viewer) |

---

## 🛠️ Technology Stack

### Backend
| Technology | Purpose | Version |
|-----------|---------|---------|
| Python | Core language | 3.11+ |
| FastAPI | REST API framework | 0.104+ |
| SQLAlchemy | Async ORM | 2.0+ |
| PostgreSQL | Relational database | 15 |
| MinIO | Object storage (S3-compatible) | Latest |
| FAISS | Vector similarity search | 1.7+ |
| scikit-learn | ML models | 1.3+ |
| spaCy / NLTK | NLP processing | Latest |
| cryptography | AES-256-GCM encryption | 41+ |
| PyJWT | JWT authentication | 2.8+ |

### Frontend
| Technology | Purpose | Version |
|-----------|---------|---------|
| React | UI framework | 18 |
| Material-UI (MUI) | Component library | 5 |
| Recharts | Data visualization | 2 |
| Axios | HTTP client | 1.6+ |
| React Router | Client-side routing | 6 |

### Infrastructure
| Technology | Purpose |
|-----------|---------|
| Docker & Docker Compose | Containerization |
| Nginx | Reverse proxy & static serving |
| GitHub Actions | CI/CD (optional) |

---

## 📦 Prerequisites

Before running SAFER, ensure you have the following installed:

- **Docker** ≥ 20.10 & **Docker Compose** ≥ 2.0
- **Node.js** ≥ 18 & **npm** ≥ 9 (for local frontend development)
- **Python** ≥ 3.11 (for local backend development)
- **Git** ≥ 2.30

---

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/tejasri-tatikonda/safer.git
cd safer
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env and update secrets for production use
```

### 3. Launch with Docker Compose

```bash
docker-compose up --build
```

### 4. Initialize the Database

```bash
# In a new terminal
docker exec -it safer-backend python /app/../scripts/init_db.py
docker exec -it safer-backend python /app/../scripts/seed_data.py
```

### 5. Access the Application

| Service | URL |
|---------|-----|
| **Frontend** | [http://localhost:3000](http://localhost:3000) |
| **Backend API** | [http://localhost:8000/api](http://localhost:8000/api) |
| **API Docs (Swagger)** | [http://localhost:8000/docs](http://localhost:8000/docs) |
| **MinIO Console** | [http://localhost:9001](http://localhost:9001) |

**Default Admin Login:**
```
Username: admin
Password: admin123
```

> ⚠️ **Change the default credentials immediately in production!**

---

## 🔧 Manual Setup (Development)

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate    # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Start the development server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend

```bash
cd frontend
npm install

# Start the development server
npm start
```

### Database

```bash
# Ensure PostgreSQL is running, then:
cd scripts
python init_db.py
python seed_data.py
```

---

## 📁 Project Structure

```
SAFER/
├── backend/                    # FastAPI backend application
│   ├── main.py                 # Application entry point
│   ├── config.py               # Configuration management
│   ├── database.py             # Database connection & session
│   ├── requirements.txt        # Python dependencies
│   ├── Dockerfile              # Backend container definition
│   ├── models/                 # SQLAlchemy ORM models
│   │   ├── user.py
│   │   ├── case.py
│   │   ├── evidence.py
│   │   └── audit.py
│   ├── schemas/                # Pydantic request/response schemas
│   │   ├── user.py
│   │   ├── case.py
│   │   ├── evidence.py
│   │   └── analysis.py
│   ├── routers/                # API route handlers
│   │   ├── auth.py
│   │   ├── cases.py
│   │   ├── evidence.py
│   │   ├── analysis.py
│   │   └── audit.py
│   ├── services/               # Business logic layer
│   │   ├── auth_service.py
│   │   ├── evidence_service.py
│   │   ├── encryption_service.py
│   │   └── minio_service.py
│   └── ml/                     # Machine learning modules
│       ├── evidence_classifier.py
│       ├── anomaly_detector.py
│       ├── similarity_search.py
│       ├── nlp_analyzer.py
│       ├── timeline_analyzer.py
│       └── hash_verification.py
├── frontend/                   # React frontend application
│   ├── public/
│   │   └── index.html
│   ├── src/
│   │   ├── App.js
│   │   ├── index.js
│   │   ├── components/         # Reusable UI components
│   │   ├── pages/              # Page-level components
│   │   ├── services/           # API client services
│   │   ├── context/            # React context providers
│   │   └── utils/              # Utility functions
│   ├── package.json
│   ├── Dockerfile
│   └── nginx.conf
├── scripts/                    # Utility scripts
│   ├── init_db.py              # Database initialization
│   ├── seed_data.py            # Sample data seeding
│   └── run_experiments.sh      # Experiment runner
├── data/                       # Data directory (gitignored)
│   ├── uploads/
│   ├── faiss_index/
│   └── models/
├── docker-compose.yml          # Multi-container orchestration
├── .env.example                # Environment variable template
├── .gitignore
├── LICENSE
└── README.md
```

---

## 🔌 API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/auth/register` | Register a new user |
| `POST` | `/api/auth/login` | Authenticate and receive JWT |
| `GET` | `/api/auth/me` | Get current user profile |
| `PUT` | `/api/auth/change-password` | Change password |

### Cases

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/cases` | List all cases (filtered by role) |
| `POST` | `/api/cases` | Create a new case |
| `GET` | `/api/cases/{id}` | Get case details |
| `PUT` | `/api/cases/{id}` | Update case |
| `DELETE` | `/api/cases/{id}` | Delete case (admin only) |
| `POST` | `/api/cases/{id}/assign` | Assign investigator |

### Evidence

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/evidence` | List evidence items |
| `POST` | `/api/evidence/upload` | Upload new evidence |
| `GET` | `/api/evidence/{id}` | Get evidence details |
| `GET` | `/api/evidence/{id}/download` | Download evidence file |
| `GET` | `/api/evidence/{id}/verify` | Verify evidence integrity |
| `GET` | `/api/evidence/{id}/chain` | Get chain of custody |

### Analysis

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/analysis/classify/{id}` | Run AI classification |
| `POST` | `/api/analysis/anomaly-scan` | Run anomaly detection |
| `POST` | `/api/analysis/similarity/{id}` | Find similar evidence |
| `POST` | `/api/analysis/nlp/{id}` | Run NLP analysis |
| `POST` | `/api/analysis/timeline/{case_id}` | Generate timeline |
| `GET` | `/api/analysis/results/{id}` | Get analysis results |

### Audit

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/audit/logs` | Get audit logs (admin) |
| `GET` | `/api/audit/logs/{user_id}` | Get user activity |

### System

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/stats` | System statistics |

---

## 📸 Screenshots

> Screenshots will be added after the UI is finalized.

| Screen | Description |
|--------|-------------|
| Dashboard | Overview with case stats, recent activity, and alerts |
| Evidence Upload | Drag-and-drop upload with progress and hash display |
| Case Manager | Case listing with filters, search, and status tracking |
| Analysis Results | AI classification results with confidence scores |
| Timeline View | Interactive timeline reconstruction visualization |
| Audit Log | Searchable, filterable audit trail viewer |

---

## 🔒 Security Considerations

SAFER implements multiple layers of security appropriate for forensic evidence handling:

- **Encryption at Rest**: All evidence files are encrypted using AES-256-GCM before storage in MinIO
- **Encryption in Transit**: All API communication over HTTPS (configure TLS in production)
- **Authentication**: JWT-based authentication with configurable token expiry
- **Authorization**: Role-based access control (RBAC) with four privilege levels
- **Integrity Verification**: Dual-hash (MD5 + SHA-256) verification with tamper detection
- **Audit Logging**: Comprehensive, immutable audit trail of all system actions
- **Input Validation**: Pydantic schema validation on all API inputs
- **SQL Injection Prevention**: Parameterized queries via SQLAlchemy ORM
- **CORS Protection**: Configurable Cross-Origin Resource Sharing policies
- **Rate Limiting**: API rate limiting to prevent abuse

> ⚠️ **This is a research prototype.** For production deployment, additional hardening is required including TLS certificate configuration, secrets management (e.g., HashiCorp Vault), network segmentation, and security auditing.

---

## 📊 Dataset Information

The system is designed to work with various types of digital forensic evidence:

- **Document files**: PDF, DOCX, TXT, CSV
- **Image files**: JPEG, PNG, TIFF, BMP
- **Network captures**: PCAP, PCAPNG
- **Disk images**: E01, DD, RAW
- **Memory dumps**: DMP, RAW
- **Log files**: EVT, EVTX, syslog

Sample data is provided via the seeding script for demonstration purposes. The ML models are trained on synthetic forensic metadata to demonstrate classification and anomaly detection capabilities.

---

## 🧪 Running Experiments

To run all ML experiments:

```bash
chmod +x scripts/run_experiments.sh
./scripts/run_experiments.sh
```

Individual experiments can also be run:

```bash
python backend/ml/evidence_classifier.py
python backend/ml/anomaly_detector.py
python backend/ml/similarity_search.py
python backend/ml/nlp_analyzer.py
python backend/ml/timeline_analyzer.py
python backend/ml/hash_verification.py
```

---

## 📄 License

This project is licensed under the **MIT License** – see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **S. Gavaskar** – Project Advisor, SRM University-AP
- **SRM University-AP** – Department of Computer Science and Engineering
- **Open-source community** – For the incredible tools and libraries that made this project possible:
  - FastAPI, React, PostgreSQL, MinIO, FAISS, scikit-learn, spaCy, Docker
- **Digital forensics research community** – For establishing the standards and best practices that guided this project's design

---

<p align="center">
  <sub>Built with ❤️ by Tejasri Tatikonda | SRM University-AP | 2024</sub>
</p>
