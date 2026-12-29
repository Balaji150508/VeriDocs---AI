import json
import os
import hashlib
from datetime import datetime
from flask import Blueprint, request, jsonify, session, send_file, current_app
from routes.auth import login_required
from database.db import get_db_connection
from services.storage_service import allowed_extension, save_uploaded_file, get_mime_type, validate_file_content
from orchestrator.pipeline import run_pipeline, run_revalidation, run_submission

apps_bp = Blueprint('applications', __name__)


def _own_app(conn, application_id, user_id):
    row = conn.execute("SELECT * FROM applications WHERE id=? AND user_id=?",
                       (application_id, user_id)).fetchone()
    return row


@apps_bp.route('/api/applications', methods=['POST'])
@login_required
def create_application():
    data = request.get_json() or {}
    service_type = data.get('service_type', '').strip()
    application_type = data.get('application_type', '').strip()

    if not service_type or not application_type:
        return jsonify({'error': 'service_type and application_type required'}), 400

    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        cur = conn.execute(
            """INSERT INTO applications (user_id, service_type, application_type, status, pipeline_stage, form_data)
               VALUES (?,?,?,?,?,?)""",
            (user_id, service_type, application_type, 'draft', 'INTAKE', json.dumps(data.get('form_data', {})))
        )
        app_id = cur.lastrowid
        conn.execute(
            "INSERT INTO audit_records (application_id, action, details, performed_by) VALUES (?,?,?,?)",
            (app_id, 'APPLICATION_CREATED',
             json.dumps({'service_type': service_type, 'application_type': application_type}),
             str(user_id))
        )

    return jsonify({'message': 'Application created', 'application_id': app_id}), 201


@apps_bp.route('/api/applications', methods=['GET'])
@login_required
def list_applications():
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        rows = conn.execute(
            "SELECT * FROM applications WHERE user_id=? ORDER BY updated_at DESC",
            (user_id,)
        ).fetchall()
    return jsonify([dict(r) for r in rows])


@apps_bp.route('/api/applications/<int:app_id>', methods=['GET'])
@login_required
def get_application(app_id):
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = _own_app(conn, app_id, user_id)
        if not row:
            return jsonify({'error': 'Not found'}), 404
        result = dict(row)
        result['form_data'] = json.loads(result.get('form_data') or '{}')
    return jsonify(result)


@apps_bp.route('/api/applications/<int:app_id>', methods=['PUT'])
@login_required
def update_application(app_id):
    user_id = session['user_id']
    data = request.get_json() or {}
    with get_db_connection(current_app) as conn:
        row = _own_app(conn, app_id, user_id)
        if not row:
            return jsonify({'error': 'Not found'}), 404

        existing = json.loads(row['form_data'] or '{}')
        if 'form_data' in data:
            existing.update(data['form_data'])
        conn.execute(
            "UPDATE applications SET form_data=?, updated_at=? WHERE id=?",
            (json.dumps(existing), datetime.utcnow().isoformat(), app_id)
        )
    return jsonify({'message': 'Updated'})


@apps_bp.route('/api/applications/<int:app_id>/documents', methods=['POST'])
@login_required
def upload_document(app_id):
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = _own_app(conn, app_id, user_id)
        if not row:
            return jsonify({'error': 'Not found'}), 404

    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['file']
    if not file.filename:
        return jsonify({'error': 'Empty filename'}), 400
    if not allowed_extension(file.filename):
        return jsonify({'error': 'File type not allowed'}), 400

    document_category = request.form.get('document_category', 'supporting_proof')
    upload_folder = current_app.config['UPLOAD_FOLDER']

    stored_filename, filepath = save_uploaded_file(file, upload_folder, file.filename)

    valid, _ = validate_file_content(filepath)
    if not valid:
        os.remove(filepath)
        return jsonify({'error': 'File content validation failed'}), 400

    sha = hashlib.sha256()
    with open(filepath, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            sha.update(chunk)
    file_hash = sha.hexdigest()
    file_size = os.path.getsize(filepath)
    mime_type = get_mime_type(filepath)

    with get_db_connection(current_app) as conn:
        cur = conn.execute(
            """INSERT INTO uploaded_documents
               (application_id, document_category, original_filename, stored_filename,
                file_hash, file_size, mime_type, upload_status)
               VALUES (?,?,?,?,?,?,?,?)""",
            (app_id, document_category, file.filename, stored_filename,
             file_hash, file_size, mime_type, 'uploaded')
        )
        doc_id = cur.lastrowid

    return jsonify({'message': 'Uploaded', 'document_id': doc_id, 'stored_filename': stored_filename}), 201


@apps_bp.route('/api/applications/<int:app_id>/documents', methods=['GET'])
@login_required
def list_documents(app_id):
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = _own_app(conn, app_id, user_id)
        if not row:
            return jsonify({'error': 'Not found'}), 404
        docs = conn.execute(
            "SELECT * FROM uploaded_documents WHERE application_id=?", (app_id,)
        ).fetchall()
    return jsonify([dict(d) for d in docs])


@apps_bp.route('/api/applications/<int:app_id>/verify', methods=['POST'])
@login_required
def verify_application(app_id):
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = _own_app(conn, app_id, user_id)
        if not row:
            return jsonify({'error': 'Not found'}), 404

    result = run_pipeline(app_id, current_app)
    return jsonify(result)


@apps_bp.route('/api/applications/<int:app_id>/verification', methods=['GET'])
@login_required
def get_verification(app_id):
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = _own_app(conn, app_id, user_id)
        if not row:
            return jsonify({'error': 'Not found'}), 404
        results = conn.execute(
            "SELECT * FROM verification_results WHERE application_id=? ORDER BY executed_at DESC",
            (app_id,)
        ).fetchall()
        logs = conn.execute(
            "SELECT * FROM agent_execution_logs WHERE application_id=? ORDER BY started_at ASC",
            (app_id,)
        ).fetchall()

    return jsonify({
        'pipeline_stage': row['pipeline_stage'],
        'status': row['status'],
        'results': [dict(r) for r in results],
        'logs': [dict(l) for l in logs],
    })


@apps_bp.route('/api/applications/<int:app_id>/discrepancies', methods=['GET'])
@login_required
def get_discrepancies(app_id):
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = _own_app(conn, app_id, user_id)
        if not row:
            return jsonify({'error': 'Not found'}), 404
        discs = conn.execute(
            "SELECT * FROM discrepancies WHERE application_id=? ORDER BY created_at ASC",
            (app_id,)
        ).fetchall()
        corrections = conn.execute(
            "SELECT * FROM correction_requests WHERE application_id=? ORDER BY created_at ASC",
            (app_id,)
        ).fetchall()
    return jsonify({
        'discrepancies': [dict(d) for d in discs],
        'correction_requests': [dict(c) for c in corrections],
    })


@apps_bp.route('/api/applications/<int:app_id>/corrections', methods=['POST'])
@login_required
def submit_correction(app_id):
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = _own_app(conn, app_id, user_id)
        if not row:
            return jsonify({'error': 'Not found'}), 404

    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['file']
    if not file.filename or not allowed_extension(file.filename):
        return jsonify({'error': 'Invalid file'}), 400

    document_category = request.form.get('document_category', 'supporting_proof')
    discrepancy_id = request.form.get('discrepancy_id')

    upload_folder = current_app.config['UPLOAD_FOLDER']
    stored_filename, filepath = save_uploaded_file(file, upload_folder, file.filename)
    valid, _ = validate_file_content(filepath)
    if not valid:
        os.remove(filepath)
        return jsonify({'error': 'File content validation failed'}), 400

    sha = hashlib.sha256()
    with open(filepath, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            sha.update(chunk)
    file_hash = sha.hexdigest()

    with get_db_connection(current_app) as conn:
        cur = conn.execute(
            """INSERT INTO uploaded_documents
               (application_id, document_category, original_filename, stored_filename,
                file_hash, file_size, mime_type, upload_status)
               VALUES (?,?,?,?,?,?,?,?)""",
            (app_id, document_category, file.filename, stored_filename,
             file_hash, os.path.getsize(filepath), get_mime_type(filepath), 'uploaded')
        )
        doc_id = cur.lastrowid

        if discrepancy_id:
            conn.execute(
                "UPDATE correction_requests SET status='uploaded' WHERE discrepancy_id=? AND application_id=?",
                (discrepancy_id, app_id)
            )

    return jsonify({'message': 'Correction document uploaded', 'document_id': doc_id}), 201


@apps_bp.route('/api/applications/<int:app_id>/revalidate', methods=['POST'])
@login_required
def revalidate(app_id):
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = _own_app(conn, app_id, user_id)
        if not row:
            return jsonify({'error': 'Not found'}), 404

        # Mark all open discrepancies as resolved — user has uploaded corrections
        conn.execute(
            "UPDATE discrepancies SET status='resolved', resolved_at=? WHERE application_id=? AND status='open'",
            (datetime.utcnow().isoformat(), app_id)
        )

    result = run_revalidation(app_id, current_app)
    return jsonify(result)


@apps_bp.route('/api/applications/<int:app_id>/autofill', methods=['POST'])
@login_required
def autofill(app_id):
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = _own_app(conn, app_id, user_id)
        if not row:
            return jsonify({'error': 'Not found'}), 404

    from agents.autofill_agent import run as autofill_run
    result = autofill_run(app_id, current_app)
    return jsonify(result)


@apps_bp.route('/api/applications/<int:app_id>/final-review', methods=['POST'])
@login_required
def final_review(app_id):
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = _own_app(conn, app_id, user_id)
        if not row:
            return jsonify({'error': 'Not found'}), 404
        conn.execute(
            "UPDATE applications SET status='ready_for_submission', pipeline_stage='FINAL_REVIEW', updated_at=? WHERE id=?",
            (datetime.utcnow().isoformat(), app_id)
        )
        form_data = json.loads(row['form_data'] or '{}')

    return jsonify({'message': 'Marked for final review', 'form_data': form_data})


@apps_bp.route('/api/applications/<int:app_id>/submit', methods=['POST'])
@login_required
def submit_application(app_id):
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = _own_app(conn, app_id, user_id)
        if not row:
            return jsonify({'error': 'Not found'}), 404

    result = run_submission(app_id, current_app)
    return jsonify(result)


@apps_bp.route('/api/applications/<int:app_id>/receipt', methods=['GET'])
@login_required
def get_receipt(app_id):
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = _own_app(conn, app_id, user_id)
        if not row:
            return jsonify({'error': 'Not found'}), 404
        sub = conn.execute(
            "SELECT * FROM submission_records WHERE application_id=? ORDER BY id DESC LIMIT 1",
            (app_id,)
        ).fetchone()

    if not sub:
        return jsonify({'error': 'No submission record found'}), 404

    ref = sub['reference_number'].replace('-', '_')
    receipt_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'receipts', f'receipt_{ref}.pdf')
    if not os.path.exists(receipt_path):
        receipt_path = receipt_path.replace('.pdf', '.txt')

    if os.path.exists(receipt_path):
        return send_file(receipt_path, as_attachment=True,
                         download_name=f'VeriDocs_Receipt_{sub["reference_number"]}.pdf')

    # Generate if missing
    from agents.receipt_agent import run as receipt_run
    result = receipt_run(app_id, current_app)
    if os.path.exists(result.get('filepath', '')):
        return send_file(result['filepath'], as_attachment=True,
                         download_name=f'VeriDocs_Receipt_{sub["reference_number"]}.pdf')

    return jsonify({'error': 'Receipt not available'}), 404


@apps_bp.route('/api/applications/<int:app_id>/tracking', methods=['GET'])
@login_required
def get_tracking(app_id):
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = _own_app(conn, app_id, user_id)
        if not row:
            return jsonify({'error': 'Not found'}), 404

        logs = conn.execute(
            "SELECT * FROM agent_execution_logs WHERE application_id=? ORDER BY started_at ASC",
            (app_id,)
        ).fetchall()
        audit = conn.execute(
            "SELECT * FROM audit_records WHERE application_id=? ORDER BY timestamp ASC",
            (app_id,)
        ).fetchall()
        sub = conn.execute(
            "SELECT * FROM submission_records WHERE application_id=? ORDER BY id DESC LIMIT 1",
            (app_id,)
        ).fetchone()
        discs = conn.execute(
            "SELECT * FROM discrepancies WHERE application_id=? ORDER BY created_at ASC",
            (app_id,)
        ).fetchall()

    STAGE_ORDER = [
        'INTAKE', 'PARSING', 'DOCUMENT_QUALITY_CHECK', 'VERIFICATION',
        'DISCREPANCY_DETECTION', 'SELF_HEALING', 'AWAITING_USER_INPUT',
        'REVALIDATION', 'FORM_AUTOFILL', 'FINAL_REVIEW', 'SUBMISSION',
        'RECEIPT', 'COMPLETED'
    ]

    stages_reached = set(l['stage'] for l in logs)
    stages_reached.add(row['pipeline_stage'])

    timeline = []
    for stage in STAGE_ORDER:
        timeline.append({
            'stage': stage,
            'reached': stage in stages_reached,
            'current': stage == row['pipeline_stage'],
        })

    return jsonify({
        'application': dict(row),
        'timeline': timeline,
        'logs': [dict(l) for l in logs],
        'audit': [dict(a) for a in audit],
        'submission': dict(sub) if sub else None,
        'discrepancies': [dict(d) for d in discs],
    })


# Official portal handoff URLs (reference only — VeriDocs AI is not affiliated)
OFFICIAL_PORTALS = {
    'passport':        {'name': 'Passport Seva Portal', 'url': 'https://www.passportindia.gov.in/AppOnlineProject/online/renderOnlinePage', 'apply_url': 'https://www.passportindia.gov.in/AppOnlineProject/online/renderOnlinePage', 'note': 'Visit Passport Seva to submit your official application.'},
    'aadhaar':         {'name': 'UIDAI Aadhaar Portal', 'url': 'https://uidai.gov.in/', 'apply_url': 'https://bhuvan.nrsc.gov.in/aadhaar/', 'note': 'Visit your nearest Aadhaar Enrolment Centre or use the UIDAI online portal.'},
    'pan':             {'name': 'Income Tax — Apply for PAN', 'url': 'https://www.incometaxindia.gov.in/en/tax-services/apply-for-pan', 'apply_url': 'https://www.onlineservices.nsdl.com/paam/endUserRegisterContact.html', 'note': 'Apply via NSDL or UTIITSL through the Income Tax portal.'},
    'voter':           {'name': 'Voter Helpline — ECI', 'url': 'https://voters.eci.gov.in/', 'apply_url': 'https://voters.eci.gov.in/', 'note': 'Register or update your Voter ID on the Election Commission of India portal.'},
    'driving_license': {'name': 'Parivahan Sewa — MoRTH', 'url': 'https://parivahan.gov.in/', 'apply_url': 'https://sarathi.parivahan.gov.in/', 'note': 'Apply for or renew your Driving Licence on Sarathi via Parivahan Sewa.'},
}


@apps_bp.route('/api/applications/<int:app_id>/required-documents', methods=['GET'])
@login_required
def get_required_documents(app_id):
    """Return service-specific required document list from service_configs."""
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = _own_app(conn, app_id, user_id)
        if not row:
            return jsonify({'error': 'Not found'}), 404

    service_type = row['service_type']
    application_type = row['application_type']

    # Dynamically load service config
    try:
        import importlib
        mod = importlib.import_module(f'service_configs.{service_type}.documents')
        required = mod.REQUIRED_DOCUMENTS.get(application_type, [])
        categories = getattr(mod, 'DOCUMENT_CATEGORIES', {})
    except (ImportError, AttributeError):
        required = []
        categories = {}

    portal = OFFICIAL_PORTALS.get(service_type, {})

    return jsonify({
        'service_type': service_type,
        'application_type': application_type,
        'required_documents': required,
        'document_categories': categories,
        'official_portal': portal,
    })


@apps_bp.route('/api/applications/<int:app_id>/review-pdf', methods=['GET'])
@login_required
def download_review_pdf(app_id):
    """Generate and download a pre-submission application review PDF."""
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = _own_app(conn, app_id, user_id)
        if not row:
            return jsonify({'error': 'Not found'}), 404

    from services.pdf_service import generate_review_pdf
    filepath = generate_review_pdf(app_id, current_app)

    if not filepath or not os.path.exists(filepath):
        return jsonify({'error': 'Could not generate review PDF'}), 500

    ext = '.pdf' if filepath.endswith('.pdf') else '.txt'
    download_name = f'VeriDocs_Review_{app_id}{ext}'
    return send_file(filepath, as_attachment=True, download_name=download_name)
