import json
from datetime import datetime
from database.db import get_db_connection

FIELD_PRIORITY = {
    'name': ['birth_cert', 'aadhaar', 'name_affidavit'],
    'dob': ['birth_cert', 'aadhaar'],
    'address': ['electricity_bill', 'rental_agreement', 'aadhaar'],
    'father': ['birth_cert'],
    'mother': ['birth_cert'],
    'place_of_birth': ['birth_cert'],
    'gender': ['aadhaar', 'voter_id'],
    'mobile': ['aadhaar'],
    'email': ['aadhaar'],
    'pin_code': ['aadhaar', 'electricity_bill'],
    'state': ['aadhaar', 'voter_id'],
    'licence_no': ['driving_licence'],
    'pan_number': ['pan_card'],
    'voter_id': ['voter_id'],
}

# Default autofill for each service (field_in_form → extracted_field_name)
SERVICE_FIELD_MAP = {
    'aadhaar': {
        'full_name': 'name', 'date_of_birth': 'dob', 'gender': 'gender',
        'mobile': 'mobile', 'present_address': 'address', 'pin_code': 'pin_code',
    },
    'pan': {
        'full_name': 'name', 'date_of_birth': 'dob', 'father_name': 'father',
        'mobile': 'mobile', 'email': 'email', 'present_address': 'address',
    },
    'voter': {
        'full_name': 'name', 'date_of_birth': 'dob', 'gender': 'gender',
        'father_name': 'father', 'present_address': 'address',
        'state': 'state', 'mobile': 'mobile',
    },
    'driving_license': {
        'full_name': 'name', 'date_of_birth': 'dob', 'present_address': 'address',
        'pin_code': 'pin_code', 'mobile': 'mobile',
        'existing_licence_number': 'licence_no',
    },
}

# Demo defaults for non-passport services
SERVICE_DEMO_DEFAULTS = {
    'aadhaar': {
        'full_name': 'Rajesh Kumar Sharma', 'date_of_birth': '15/08/1988',
        'gender': 'Male', 'mobile': '+91-9876543210',
        'present_address': 'Flat 4B, Green Valley Apartments, Koramangala, Bengaluru - 560034',
        'pin_code': '560034', 'enrolment_centre': 'Nearest Aadhaar Enrolment Centre',
    },
    'pan': {
        'full_name': 'Rajesh Kumar Sharma', 'date_of_birth': '15/08/1988',
        'father_name': 'Ramesh Chandra Sharma', 'mobile': '+91-9876543210',
        'email': 'rajesh.sharma@example.com',
        'present_address': 'Flat 4B, Green Valley Apartments, Koramangala, Bengaluru - 560034',
        'applicant_status': 'Indian Citizen', 'application_category': 'Individual',
    },
    'voter': {
        'full_name': 'Rajesh Kumar Sharma', 'date_of_birth': '15/08/1988',
        'gender': 'Male', 'father_name': 'Ramesh Chandra Sharma',
        'present_address': 'Flat 4B, Green Valley Apartments, Koramangala, Bengaluru - 560034',
        'state': 'Karnataka', 'district': 'Bengaluru Urban',
        'assembly_constituency': 'Shivajinagar', 'mobile': '+91-9876543210',
    },
    'driving_license': {
        'full_name': 'Rajesh Kumar Sharma', 'date_of_birth': '15/08/1988',
        'present_address': 'Flat 4B, Green Valley Apartments, Koramangala, Bengaluru - 560034',
        'pin_code': '560034', 'mobile': '+91-9876543210',
        'blood_group': 'B+', 'licence_category': 'LMV',
        'rto_office': 'Bengaluru (North) RTO',
    },
}


def _best_value(field, all_fields_by_doc):
    """Pick best value for a field across docs, using priority order."""
    priority = FIELD_PRIORITY.get(field, [])
    for preferred_doc_key in priority:
        for doc_name, fields in all_fields_by_doc.items():
            if preferred_doc_key in doc_name.lower() and field in fields:
                return fields[field], doc_name
    # Fallback: first non-null across all docs
    for doc_name, fields in all_fields_by_doc.items():
        if field in fields and fields[field]:
            return fields[field], doc_name
    return None, None


def _run_service_autofill(application_id, app, service_type, all_fields_by_doc, conn, app_row):
    """Autofill for Aadhaar, PAN, Voter ID, Driving Licence services."""
    field_map = SERVICE_FIELD_MAP.get(service_type, {})
    demo_defaults = {}  # No hardcoded personal demo data — use real extracted values only

    autofill = {}
    sources = {}

    # Extract from documents using field map
    for form_field, extracted_field in field_map.items():
        val, src = _best_value(extracted_field, all_fields_by_doc)
        if val:
            autofill[form_field] = val
            sources[form_field] = src

    # Only apply neutral non-personal defaults (not demo personal data)
    SAFE_DEFAULTS = {'country': 'India', 'application_category': 'Normal'}
    for k, v in SAFE_DEFAULTS.items():
        autofill.setdefault(k, v)

    # Mark any unextracted fields as empty so user fills them in
    for field in field_map.keys():
        if field not in autofill:
            autofill[field] = ''

    # Merge into existing form_data
    existing = json.loads(app_row['form_data'] or '{}')
    existing.update(autofill)
    existing['_autofill_sources'] = sources

    conn.execute(
        "UPDATE applications SET form_data=?, updated_at=? WHERE id=?",
        (json.dumps(existing), datetime.utcnow().isoformat(), application_id)
    )
    conn.execute(
        """INSERT INTO agent_execution_logs (application_id, agent_name, stage, status, log_data, completed_at)
           VALUES (?,?,?,?,?,?)""",
        (application_id, 'AutofillAgent', 'FORM_AUTOFILL', 'completed',
         json.dumps({'service': service_type, 'fields_filled': len(autofill)}),
         datetime.utcnow().isoformat())
    )
    return {'status': 'completed', 'autofill': autofill, 'sources': sources, 'service': service_type}


def run(application_id, app):
    """Populate application form from verified extracted fields (service-aware)."""
    with get_db_connection(app) as conn:
        app_row = conn.execute("SELECT * FROM applications WHERE id=?", (application_id,)).fetchone()
        service_type = app_row['service_type'] if app_row else 'passport'

        docs = conn.execute(
            "SELECT * FROM uploaded_documents WHERE application_id=?",
            (application_id,)
        ).fetchall()

        all_fields_by_doc = {}
        for doc in docs:
            fields = conn.execute(
                "SELECT field_name, field_value FROM extracted_fields WHERE document_id=?",
                (doc['id'],)
            ).fetchall()
            all_fields_by_doc[doc['original_filename']] = {
                f['field_name']: f['field_value'] for f in fields
            }

        # For non-passport services, use service-specific field map + demo defaults
        if service_type != 'passport':
            return _run_service_autofill(application_id, app, service_type, all_fields_by_doc, conn, app_row)

        # Build the autofill map (passport)
        autofill = {}
        sources = {}

        # Name
        name_val, name_src = _best_value('name', all_fields_by_doc)
        if not name_val:
            # Try name_new from affidavit
            for doc_name, fields in all_fields_by_doc.items():
                if 'name_new' in fields:
                    name_val, name_src = fields['name_new'], doc_name
                    break
        if name_val:
            parts = name_val.split()
            autofill['given_name'] = ' '.join(parts[:-1]) if len(parts) > 1 else name_val
            autofill['surname'] = parts[-1] if len(parts) > 1 else ''
            autofill['full_name'] = name_val
            sources['full_name'] = name_src

        # DOB
        dob_val, dob_src = _best_value('dob', all_fields_by_doc)
        if dob_val:
            autofill['date_of_birth'] = dob_val
            sources['date_of_birth'] = dob_src

        # Address
        addr_val, addr_src = _best_value('address', all_fields_by_doc)
        if addr_val:
            autofill['present_address'] = addr_val
            autofill['permanent_address'] = addr_val
            sources['present_address'] = addr_src

        # Place of birth
        pob_val, pob_src = _best_value('place_of_birth', all_fields_by_doc)
        if pob_val:
            autofill['place_of_birth'] = pob_val
            sources['place_of_birth'] = pob_src

        # Family info
        father_val, father_src = _best_value('father', all_fields_by_doc)
        if father_val:
            autofill['father_name'] = father_val
            sources['father_name'] = father_src

        mother_val, mother_src = _best_value('mother', all_fields_by_doc)
        if mother_val:
            autofill['mother_name'] = mother_val
            sources['mother_name'] = mother_src

        # Non-extracted static defaults (safe/neutral — not personal data)
        autofill.setdefault('citizenship', 'Indian')
        autofill.setdefault('application_category', 'Normal')
        autofill.setdefault('passport_type', 'Ordinary')
        autofill.setdefault('booklet_preference', '36 Pages')
        autofill.setdefault('previous_passport', 'No')
        autofill.setdefault('country', 'India')
        # Mark fields not extracted so user knows to fill them manually
        for field in ['given_name','surname','full_name','date_of_birth','place_of_birth',
                      'gender','marital_status','father_name','mother_name','mobile',
                      'email','present_address','permanent_address','city','district',
                      'state','pin_code','emergency_contact']:
            if field not in autofill:
                autofill[field] = ''   # empty — user must fill

        # Merge into application form_data
        app_row = conn.execute("SELECT form_data FROM applications WHERE id=?", (application_id,)).fetchone()
        form_data = json.loads(app_row['form_data'] or '{}')
        form_data.update(autofill)
        form_data['_autofill_sources'] = sources

        conn.execute(
            "UPDATE applications SET form_data=?, updated_at=? WHERE id=?",
            (json.dumps(form_data), datetime.utcnow().isoformat(), application_id)
        )

        conn.execute(
            """INSERT INTO agent_execution_logs (application_id, agent_name, stage, status, log_data, completed_at)
               VALUES (?,?,?,?,?,?)""",
            (application_id, 'AutofillAgent', 'FORM_AUTOFILL', 'completed',
             json.dumps({'fields_filled': len(autofill)}),
             datetime.utcnow().isoformat())
        )

    return {'status': 'completed', 'autofill': autofill, 'sources': sources}
