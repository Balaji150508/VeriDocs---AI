# VeriDocs AI

**The AI review that happens before the real review.**

VeriDocs AI is an AI-powered government document application preparation and verification platform. It allows citizens to fill multi-step application forms, upload supporting documents, run automated cross-document verification, resolve discrepancies through a self-healing workflow, and submit to simulated government gateways.

> **Important:** VeriDocs AI is an independent prototype for demonstration purposes. It is not affiliated with any government department. All reference numbers generated are simulated and not official government application numbers. For actual applications, use the respective official government portals.

---

## Features

- **5 Government Service Modules:** Passport, Aadhaar, PAN Card, Voter ID, Driving Licence
- **Multi-step Application Forms:** 8 sections for Passport (personal, family, contact, address, previous passport, application details, supporting documents)
- **Document Upload Centre:** Drag-and-drop, PDF/JPG/PNG support, file content validation, SHA-256 hashing
- **9 AI Agents:** Ingest, Quality Check, Identity Validation, Cross-Document Matching, Discrepancy Detection, Self-Healing, Autofill, Gateway Submission, Receipt Generation
- **Self-Healing Correction Workflow:** Pipeline pauses on discrepancies, requests specific documents, revalidates after upload
- **Form Autofill:** 24 fields auto-populated from verified documents for the Passport module
- **Simulated Government Gateways:** Generates realistic demo reference numbers (ARN-2026-IN-XXXX)
- **PDF Receipt Generation:** Downloadable receipt with applicant details, audit hash, disclaimer
- **Application Tracking:** Full timeline from Draft → Completed
- **Secure Database:** SQLite with password hashing, session management, ownership checks

---

## Technology Stack

| Component | Technology |
|-----------|-----------|
| Backend | Python 3.12, Flask 3.x |
| Data Validation | Pydantic v2 |
| Database | SQLite (via Python `sqlite3`) |
| OCR | PyMuPDF (PDF text), Tesseract (images, if available) |
| PDF Generation | ReportLab |
| Image Processing | Pillow |
| Password Hashing | Werkzeug |
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| Name Matching | Python `difflib.SequenceMatcher` |

---

## AI Agent Architecture

```
INTAKE
  ↓
IngestAgent          — Document type detection, SHA-256 hashing
  ↓
DocumentQualityAgent — Magic-byte validation, file size checks, quality scoring
  ↓
ValidatorAgent       — Field extraction via OCR/demo mode, field validation
  ↓
CrossDocumentAgent   — Cross-document name/DOB/address comparison (fuzzy matching)
  ↓
DiscrepancyAgent     — Mismatch deduplication, discrepancy record creation
  ↓
  ├── [if discrepancies]
  │   SelfHealingAgent        — Generates specific correction requests
  │   ↓
  │   AWAITING_USER_INPUT     — Pipeline pauses; user uploads correction docs
  │   ↓
  │   [loop back to CrossDocumentAgent on revalidation]
  │
  └── [if no open discrepancies]
      AutofillAgent           — Populates application form from verified fields
      ↓
      FINAL_REVIEW            — User confirms form before submission
      ↓
      GatewayAgent            — Simulates government gateway; generates ARN
      ↓
      ReceiptAgent            — Generates PDF receipt with audit trail
      ↓
      COMPLETED
```

---

## Pipeline States

`INTAKE → PARSING → DOCUMENT_QUALITY_CHECK → VERIFICATION → DISCREPANCY_DETECTION → SELF_HEALING → AWAITING_USER_INPUT → REVALIDATION → FORM_AUTOFILL → FINAL_REVIEW → SUBMISSION → RECEIPT → COMPLETED`

---

## Project Structure

```
VeriDocs-AI/
├── app.py                      # Flask application factory
├── config.py                   # Configuration (env-driven)
├── requirements.txt            # Python dependencies
│
├── agents/                     # 9 AI agent modules
│   ├── ingest_agent.py
│   ├── document_quality_agent.py
│   ├── validator_agent.py
│   ├── cross_document_agent.py
│   ├── discrepancy_agent.py
│   ├── self_healing_agent.py
│   ├── autofill_agent.py
│   ├── gateway_agent.py
│   └── receipt_agent.py
│
├── orchestrator/               # Pipeline state machine
│   ├── pipeline.py
│   └── state_machine.py
│
├── routes/                     # Flask blueprints
│   ├── auth.py                 # /api/auth/*
│   ├── dashboard.py            # /api/dashboard, /api/services
│   ├── applications.py         # /api/applications/*
│   ├── documents.py            # (document helpers)
│   ├── verification.py         # (verification helpers)
│   └── demo.py                 # /api/demo/*
│
├── services/                   # Shared services
│   ├── ocr_service.py          # OCR + demo extraction mode
│   ├── storage_service.py      # File validation, secure upload
│   ├── audit_service.py
│   ├── pdf_service.py
│   └── validation_service.py
│
├── service_configs/            # Per-service schemas and rules
│   ├── passport/
│   ├── aadhaar/
│   ├── pan/
│   ├── voter/
│   └── driving_license/
│
├── database/
│   ├── db.py                   # SQLite connection context manager
│   └── models.py               # Table definitions + init_db()
│
├── templates/                  # Jinja2 HTML templates
│   ├── index.html              # Landing page
│   ├── login.html / register.html
│   ├── dashboard.html
│   ├── services.html
│   ├── application_form.html
│   ├── upload.html
│   ├── verification.html       # AI verification dashboard
│   ├── corrections.html        # Self-healing correction centre
│   ├── autofill.html           # 24-field review
│   ├── submission.html         # Gateway submission
│   ├── tracking.html           # Timeline tracking
│   └── demo.html               # Guided demo page
│
├── static/
│   ├── css/style.css           # Design system (navy/indigo/purple)
│   ├── css/dashboard.css
│   ├── css/responsive.css
│   ├── js/main.js
│   ├── js/application.js       # Multi-step form logic
│   ├── js/upload.js
│   ├── js/verification.js      # Agent polling & real-time updates
│   └── js/tracking.js
│
├── tests/
│   └── test_pipeline.py        # 33 automated tests
│
├── uploads/                    # Uploaded files (auto-created)
└── instance/                   # SQLite database (auto-created)
```

---

## Installation

### Prerequisites
- Python 3.10+
- pip

### Setup

```bash
# 1. Navigate to project
cd /workshop/VeriDocs-AI

# 2. Create virtual environment
python3 -m venv venv

# 3. Activate virtual environment
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# 4. Install dependencies
pip install flask pydantic pillow reportlab pymupdf pytesseract werkzeug

# 5. (Optional) Set a secret key
export SECRET_KEY="your-secret-key-here"
```

---

## Running the Application

```bash
cd /workshop/VeriDocs-AI
/workshop/venv/bin/python app.py
```

Open: **http://localhost:5000**

The database and uploads directory are created automatically on first run.

### Demo Login

| Field    | Value          |
|----------|----------------|
| Username | `demo`         |
| Password | `demo123`      |

---

## Demo Walkthrough — Passport Application

The Live Demo page (`/demo`) guides you through all steps:

### 1. Automatic Demo
1. Go to `/demo` after logging in
2. Click **"1. Setup Demo Application"** — creates a passport application with synthetic applicant data
3. Click **"2. Run AI Verification"** — detects deliberate discrepancies:
   - **Name mismatch:** "Rajesh K. Sharma" (Aadhaar) ≠ "Rajesh Kumar Sharma" (Birth Cert)
   - **Address gap:** 289-day gap from Delhi → Bengaluru requires proof
4. Click **"3. Upload Correction Docs"** — uploads Name Affidavit and Rental Agreement
5. Click **"4. Revalidate & Complete"** — pipeline resumes, autofills 24 form fields
6. Follow links to review form → submit → download receipt

### 2. Manual Demo via API

```bash
# Login
curl -c cookies.txt -X POST http://localhost:5000/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"demo","password":"demo123"}'

# Create demo app
APP_ID=$(curl -b cookies.txt -X POST http://localhost:5000/api/demo/setup | python3 -c "import sys,json; print(json.load(sys.stdin)['application_id'])")

# Upload initial docs
curl -b cookies.txt -X POST "http://localhost:5000/api/demo/upload-sample/aadhaar_sample?app_id=$APP_ID"
curl -b cookies.txt -X POST "http://localhost:5000/api/demo/upload-sample/birth_cert_sample?app_id=$APP_ID"
curl -b cookies.txt -X POST "http://localhost:5000/api/demo/upload-sample/electricity_bill_sample?app_id=$APP_ID"

# Run verification (detects 2 discrepancies)
curl -b cookies.txt -X POST "http://localhost:5000/api/applications/$APP_ID/verify"

# Upload corrections
curl -b cookies.txt -X POST "http://localhost:5000/api/demo/upload-sample/name_affidavit_sample?app_id=$APP_ID"
curl -b cookies.txt -X POST "http://localhost:5000/api/demo/upload-sample/rental_agreement_sample?app_id=$APP_ID"

# Revalidate (gets disc IDs first)
DISC_IDS=$(curl -b cookies.txt "http://localhost:5000/api/applications/$APP_ID/discrepancies" | python3 -c "import sys,json; d=json.load(sys.stdin); print(json.dumps([x['id'] for x in d['discrepancies'] if x['status']=='open']))")
curl -b cookies.txt -X POST "http://localhost:5000/api/applications/$APP_ID/revalidate" \
  -H 'Content-Type: application/json' -d "{\"discrepancy_ids\": $DISC_IDS}"

# Submit
curl -b cookies.txt -X POST "http://localhost:5000/api/applications/$APP_ID/final-review"
curl -b cookies.txt -X POST "http://localhost:5000/api/applications/$APP_ID/submit"

# Track
curl -b cookies.txt "http://localhost:5000/api/applications/$APP_ID/tracking"
```

---

## API Endpoints

### Authentication
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/auth/register` | Register new user |
| POST | `/api/auth/login` | Login |
| POST | `/api/auth/logout` | Logout |

### Dashboard & Services
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/dashboard` | User dashboard data |
| GET | `/api/services` | All 5 service definitions |

### Applications
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/applications` | Create application |
| GET | `/api/applications` | List user's applications |
| GET | `/api/applications/<id>` | Get application |
| PUT | `/api/applications/<id>` | Update form data |

### Documents & Verification
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/applications/<id>/documents` | Upload document |
| GET | `/api/applications/<id>/documents` | List documents |
| POST | `/api/applications/<id>/verify` | Run AI pipeline |
| GET | `/api/applications/<id>/verification` | Get pipeline status |
| GET | `/api/applications/<id>/discrepancies` | Get discrepancies |
| POST | `/api/applications/<id>/corrections` | Upload correction doc |
| POST | `/api/applications/<id>/revalidate` | Re-run after corrections |

### Submission & Tracking
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/applications/<id>/autofill` | Run autofill agent |
| POST | `/api/applications/<id>/final-review` | Mark ready for submission |
| POST | `/api/applications/<id>/submit` | Submit to gateway |
| GET | `/api/applications/<id>/receipt` | Download PDF receipt |
| GET | `/api/applications/<id>/tracking` | Get tracking timeline |

### Demo
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/demo/setup` | Create demo application |
| POST | `/api/demo/upload-sample/<type>` | Upload synthetic document |
| POST | `/api/demo/reset` | Reset demo state |
| GET | `/api/demo/status` | Get demo status |

---

## Running Tests

```bash
cd /workshop/VeriDocs-AI
/workshop/venv/bin/python -m pytest tests/ -v
```

**33 tests** covering:
- User registration and authentication
- Application creation for all 5 services
- File type and content validation
- Demo extraction mode (all document types)
- Name similarity and date normalization
- SHA-256 hash generation
- Gateway reference number generation
- Pipeline state machine transitions
- Discrepancy deduplication
- Complete end-to-end Passport workflow

---

## Security Considerations

This prototype implements:
- Werkzeug `generate_password_hash` / `check_password_hash` (PBKDF2-HMAC-SHA256)
- Flask session-based authentication with `SESSION_COOKIE_HTTPONLY=True`
- File content validation via magic bytes (not just extension)
- Secure filenames via `werkzeug.utils.secure_filename`
- Application ownership checks on every endpoint
- SHA-256 audit hash on every submission
- Input validation on all API endpoints

**NOT implemented** (not suitable for production):
- HTTPS (configure with a production WSGI server)
- CSRF tokens (would require Flask-WTF)
- Rate limiting
- Real government API integration

---

## Known Limitations

1. **Demo mode only:** Document extraction uses pre-configured synthetic data. Real OCR with Tesseract requires actual scanned documents.
2. **Simulated gateways:** Reference numbers are for demonstration only.
3. **SQLite:** Suitable for local demo. Use PostgreSQL for production.
4. **No biometrics:** Aadhaar enrolment requires in-person biometric capture at an authorised centre.
5. **Rules are illustrative:** Document requirements shown are for demonstration. Always verify current requirements at official government portals.

---

## Official Government Portals

- **Passport:** https://www.passportindia.gov.in/
- **Aadhaar:** https://uidai.gov.in/
- **PAN Card:** https://www.incometax.gov.in/
- **Voter ID:** https://voters.eci.gov.in/
- **Driving Licence:** https://parivahan.gov.in/

---

## Disclaimer

VeriDocs AI is an independent prototype developed for demonstration and educational purposes. It is not affiliated with, endorsed by, or connected to any Indian government department or agency. No real government data is processed. All applicant information used in demonstrations is entirely fictional.
