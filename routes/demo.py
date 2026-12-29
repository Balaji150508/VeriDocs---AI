import os
import json
import uuid
import hashlib
from datetime import datetime
from flask import Blueprint, jsonify, session, current_app, request
from routes.auth import login_required
from database.db import get_db_connection

demo_bp = Blueprint('demo', __name__)

# Valid PDF magic bytes followed by minimal content
_PDF_STUB = b'%PDF-1.4\n1 0 obj\n<</Type /Catalog>>\nendobj\n%%EOF\n'

# Map URL doc_type to (original_filename, content, category)
# Filenames contain the OCR-service demo key so extract_fields_from_file() returns demo data.
SAMPLE_DOCS = {
    # initial documents
    'aadhaar_sample':          ('aadhaar_sample.pdf',        _PDF_STUB, 'identity_proof'),
    'birth_cert_sample':       ('birth_cert_sample.pdf',     _PDF_STUB, 'dob_proof'),
    'electricity_bill_sample': ('electricity_bill_sample.pdf', _PDF_STUB, 'address_proof'),
    # correction documents
    'name_affidavit_sample':   ('name_affidavit_sample.pdf', _PDF_STUB, 'name_affidavit'),
    'rental_agreement_sample': ('rental_agreement_sample.pdf', _PDF_STUB, 'rental_agreement'),
    # bare-name aliases kept for backwards compat
    'aadhaar':          ('aadhaar_sample.pdf',        _PDF_STUB, 'identity_proof'),
    'birth_cert':       ('birth_cert_sample.pdf',     _PDF_STUB, 'dob_proof'),
    'electricity_bill': ('electricity_bill_sample.pdf', _PDF_STUB, 'address_proof'),
    'name_affidavit':   ('name_affidavit_sample.pdf', _PDF_STUB, 'name_affidavit'),
    'rental_agreement': ('rental_agreement_sample.pdf', _PDF_STUB, 'rental_agreement'),
}


def _resolve_app_id(user_id, app):
    """Get app_id from request (query param, JSON body) or fall back to latest demo app."""
    app_id = request.args.get('app_id') or request.args.get('application_id')
    if not app_id and request.is_json:
        app_id = (request.get_json() or {}).get('application_id') or \
                 (request.get_json() or {}).get('app_id')
    if app_id:
        try:
            return int(app_id)
        except (TypeError, ValueError):
            pass
    # Fall back: latest passport demo app for this user
    with get_db_connection(app) as conn:
        row = conn.execute(
            "SELECT id FROM applications WHERE user_id=? AND service_type='passport' "
            "ORDER BY created_at DESC LIMIT 1",
            (user_id,)
        ).fetchone()
    return row['id'] if row else None


@demo_bp.route('/api/demo/setup', methods=['POST'])
@login_required
def setup_demo():
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        cur = conn.execute(
            """INSERT INTO applications
               (user_id, service_type, application_type, status, pipeline_stage, form_data)
               VALUES (?,?,?,?,?,?)""",
            (user_id, 'passport', 'fresh_passport', 'draft', 'INTAKE',
             json.dumps({
                 'given_name': 'Rajesh Kumar',
                 'surname': 'Sharma',
                 'full_name': 'Rajesh Kumar Sharma',
                 'dob': '15/08/1988',
                 'place_of_birth': 'New Delhi',
                 'gender': 'Male',
                 'citizenship': 'Indian',
                 'father_name': 'Ramesh Chandra Sharma',
                 'mother_name': 'Sunita Sharma',
                 'mobile': '9876543210',
                 'email': 'rajesh.sharma@demo.example',
                 'present_house': 'Flat 4B',
                 'present_street': 'Green Valley Apartments, Koramangala',
                 'present_city': 'Bengaluru',
                 'present_state': 'Karnataka',
                 'present_pin': '560034',
                 'present_country': 'India',
             }))
        )
        app_id = cur.lastrowid
        conn.execute(
            "INSERT INTO audit_records (application_id, action, details, performed_by) VALUES (?,?,?,?)",
            (app_id, 'DEMO_SETUP', json.dumps({'service': 'passport'}), str(user_id))
        )
    return jsonify({'message': 'Demo application created', 'application_id': app_id}), 201


@demo_bp.route('/api/demo/upload-sample/<doc_type>', methods=['POST'])
@login_required
def upload_sample(doc_type):
    user_id = session['user_id']

    if doc_type not in SAMPLE_DOCS:
        return jsonify({'error': f'Unknown sample doc type: {doc_type}. '
                                 f'Valid types: {list(SAMPLE_DOCS.keys())}'}), 400

    app_id = _resolve_app_id(user_id, current_app)
    if not app_id:
        return jsonify({'error': 'No application_id provided and no demo application found'}), 400

    with get_db_connection(current_app) as conn:
        row = conn.execute(
            "SELECT id FROM applications WHERE id=? AND user_id=?", (app_id, user_id)
        ).fetchone()
        if not row:
            return jsonify({'error': 'Application not found or access denied'}), 404

    filename, content, category = SAMPLE_DOCS[doc_type]
    upload_folder = current_app.config['UPLOAD_FOLDER']
    os.makedirs(upload_folder, exist_ok=True)

    stored = f"{uuid.uuid4().hex}_{filename}"
    filepath = os.path.join(upload_folder, stored)
    with open(filepath, 'wb') as f:
        f.write(content)

    file_hash = hashlib.sha256(content).hexdigest()

    # Determine the demo extraction key (strip _sample suffix)
    demo_key = doc_type.replace('_sample', '')
    from services.ocr_service import DEMO_EXTRACTION
    demo_fields = DEMO_EXTRACTION.get(demo_key, {})

    with get_db_connection(current_app) as conn:
        cur = conn.execute(
            """INSERT INTO uploaded_documents
               (application_id, document_category, original_filename, stored_filename,
                file_hash, file_size, mime_type, upload_status)
               VALUES (?,?,?,?,?,?,?,?)""",
            (app_id, category, filename, stored,
             file_hash, len(content), 'application/pdf', 'uploaded')
        )
        doc_id = cur.lastrowid

        # Pre-insert the known demo extracted fields so OCR is bypassed
        # and the pipeline uses the right demo data (not filename-based detection)
        if demo_fields:
            for field_name, field_value in demo_fields.items():
                if field_name.startswith('_'):
                    continue
                conn.execute(
                    """INSERT INTO extracted_fields
                       (document_id, field_name, field_value, confidence, source)
                       VALUES (?,?,?,?,?)""",
                    (doc_id, field_name, str(field_value), 0.99, filename)
                )
            # Mark as already extracted so pipeline can skip to cross-document stage
            conn.execute(
                "UPDATE uploaded_documents SET upload_status='extracted' WHERE id=?",
                (doc_id,)
            )

    return jsonify({
        'message': f'Sample {doc_type} uploaded',
        'document_id': doc_id,
        'filename': filename,
        'category': category,
        'application_id': app_id,
    }), 201


@demo_bp.route('/api/demo/reset', methods=['POST'])
@login_required
def reset_demo():
    user_id = session['user_id']
    # Accept app_id from body or query; if absent reset the latest demo app
    app_id = _resolve_app_id(user_id, current_app)
    if not app_id:
        return jsonify({'message': 'No demo application to reset'}), 200

    with get_db_connection(current_app) as conn:
        row = conn.execute(
            "SELECT id FROM applications WHERE id=? AND user_id=?", (app_id, user_id)
        ).fetchone()
        if not row:
            return jsonify({'error': 'Not found'}), 404

        docs = conn.execute(
            "SELECT stored_filename FROM uploaded_documents WHERE application_id=?",
            (app_id,)
        ).fetchall()
        upload_folder = current_app.config['UPLOAD_FOLDER']
        for d in docs:
            fp = os.path.join(upload_folder, d['stored_filename'])
            if os.path.exists(fp):
                try:
                    os.remove(fp)
                except OSError:
                    pass

        conn.execute(
            "DELETE FROM extracted_fields WHERE document_id IN "
            "(SELECT id FROM uploaded_documents WHERE application_id=?)",
            (app_id,)
        )
        for table in ['uploaded_documents', 'verification_results', 'discrepancies',
                      'correction_requests', 'agent_execution_logs',
                      'audit_records', 'submission_records']:
            conn.execute(f"DELETE FROM {table} WHERE application_id=?", (app_id,))

        conn.execute(
            "UPDATE applications SET status='draft', pipeline_stage='INTAKE', "
            "form_data=?, updated_at=? WHERE id=?",
            (json.dumps({
                'given_name': 'Rajesh Kumar', 'surname': 'Sharma',
                'full_name': 'Rajesh Kumar Sharma',
            }), datetime.utcnow().isoformat(), app_id)
        )

    return jsonify({'message': 'Demo reset successfully', 'application_id': app_id})


@demo_bp.route('/api/demo/status', methods=['GET'])
@login_required
def demo_status():
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = conn.execute(
            "SELECT * FROM applications WHERE user_id=? AND service_type='passport' "
            "ORDER BY created_at DESC LIMIT 1",
            (user_id,)
        ).fetchone()
        if not row:
            return jsonify({'has_demo': False})
        docs = conn.execute(
            "SELECT document_category, original_filename, upload_status "
            "FROM uploaded_documents WHERE application_id=?",
            (row['id'],)
        ).fetchall()
        discs = conn.execute(
            "SELECT * FROM discrepancies WHERE application_id=?", (row['id'],)
        ).fetchall()
    return jsonify({
        'has_demo': True,
        'application_id': row['id'],
        'status': row['status'],
        'pipeline_stage': row['pipeline_stage'],
        'documents': [dict(d) for d in docs],
        'discrepancies': [dict(d) for d in discs],
    })
