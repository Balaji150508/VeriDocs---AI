import json
from datetime import datetime
from difflib import SequenceMatcher
from database.db import get_db_connection


def name_similarity(a, b):
    if not a or not b:
        return 0.0
    a, b = a.strip().lower(), b.strip().lower()
    return SequenceMatcher(None, a, b).ratio()


def normalize_date(date_str):
    """Return (day, month, year) tuple or None."""
    from datetime import datetime as dt
    if not date_str:
        return None
    formats = ['%d/%m/%Y', '%d-%m-%Y', '%d-%b-%Y', '%Y-%m-%d', '%d %b %Y']
    for fmt in formats:
        try:
            d = dt.strptime(date_str.strip(), fmt)
            return (d.day, d.month, d.year)
        except ValueError:
            continue
    return None


def run(application_id, app):
    """Compare extracted fields across documents (service-aware thresholds)."""
    comparisons = []
    mismatches = []

    with get_db_connection(app) as conn:
        # Load service-specific threshold
        app_row = conn.execute("SELECT service_type FROM applications WHERE id=?", (application_id,)).fetchone()
        service_type = app_row['service_type'] if app_row else 'passport'
        try:
            import importlib
            rules_mod = importlib.import_module(f'service_configs.{service_type}.rules')
            name_threshold = getattr(rules_mod, 'NAME_SIMILARITY_THRESHOLD', 0.90)
        except (ImportError, AttributeError):
            name_threshold = 0.90

        docs = conn.execute(
            "SELECT * FROM uploaded_documents WHERE application_id=? AND upload_status='extracted'",
            (application_id,)
        ).fetchall()

        # Check which correction/resolution documents are present
        all_categories = {d['document_category'] for d in docs}
        all_filenames_lower = {d['original_filename'].lower() for d in docs}
        has_name_affidavit = 'name_affidavit' in all_categories or \
                             any('affidavit' in fn for fn in all_filenames_lower)
        has_rental_agreement = 'rental_agreement' in all_categories or \
                               any('rental' in fn for fn in all_filenames_lower)

        # Collect all fields per document
        doc_fields = {}
        for doc in docs:
            fields = conn.execute(
                "SELECT field_name, field_value FROM extracted_fields WHERE document_id=?",
                (doc['id'],)
            ).fetchall()
            doc_fields[doc['id']] = {
                'filename': doc['original_filename'],
                'category': doc['document_category'],
                'fields': {f['field_name']: f['field_value'] for f in fields}
            }

        doc_list = list(doc_fields.values())

        # Compare name fields across documents
        name_keys = ['name', 'tenant_name', 'name_new']
        all_names = []
        for d in doc_list:
            for k in name_keys:
                if k in d['fields'] and d['fields'][k]:
                    all_names.append({'source': d['filename'], 'field': k, 'value': d['fields'][k]})

        for i in range(len(all_names)):
            for j in range(i + 1, len(all_names)):
                a, b = all_names[i], all_names[j]
                sim = name_similarity(a['value'], b['value'])
                match = sim >= name_threshold
                comp = {
                    'field': 'name',
                    'doc1': a['source'], 'val1': a['value'],
                    'doc2': b['source'], 'val2': b['value'],
                    'similarity': round(sim, 3),
                    'match': match,
                }
                comparisons.append(comp)
                if not match and not has_name_affidavit:
                    mismatches.append(comp)

        # Compare DOB fields
        dob_keys = ['dob']
        all_dobs = []
        for d in doc_list:
            for k in dob_keys:
                if k in d['fields'] and d['fields'][k]:
                    all_dobs.append({'source': d['filename'], 'value': d['fields'][k]})

        for i in range(len(all_dobs)):
            for j in range(i + 1, len(all_dobs)):
                a, b = all_dobs[i], all_dobs[j]
                na, nb = normalize_date(a['value']), normalize_date(b['value'])
                match = (na == nb) if (na and nb) else False
                comp = {
                    'field': 'dob',
                    'doc1': a['source'], 'val1': a['value'],
                    'doc2': b['source'], 'val2': b['value'],
                    'match': match,
                }
                comparisons.append(comp)
                if not match and na and nb:
                    mismatches.append(comp)

        # Address comparison — check against simulated registry
        # Simulated registry: historical address Delhi, current Bengaluru, gap 289 days
        address_keys = ['address']
        address_gap_added = False
        for d in doc_list:
            for k in address_keys:
                if k in d['fields'] and d['fields'][k] and not address_gap_added:
                    addr_val = d['fields'][k].lower()
                    # Demo: any document showing Bengaluru triggers the historical gap
                    if 'bengaluru' in addr_val or 'bangalore' in addr_val:
                        comp = {
                            'field': 'address',
                            'doc1': d['filename'], 'val1': d['fields'][k],
                            'doc2': 'Government Registry',
                            'val2': 'Historical address: New Delhi (gap of 289 days before current Bengaluru address)',
                            'match': False,
                            'note': 'Address continuity gap of 289 days detected — proof of residence required for gap period',
                        }
                        comparisons.append(comp)
                        if not has_rental_agreement:
                            mismatches.append(comp)
                        address_gap_added = True

        conn.execute(
            """INSERT INTO verification_results (application_id, agent_name, status, result_data)
               VALUES (?,?,?,?)""",
            (application_id, 'CrossDocumentAgent', 'completed',
             json.dumps({'comparisons': len(comparisons), 'mismatches': mismatches, 'mismatch_count': len(mismatches), 'details': comparisons}))
        )
        conn.execute(
            """INSERT INTO agent_execution_logs (application_id, agent_name, stage, status, log_data, completed_at)
               VALUES (?,?,?,?,?,?)""",
            (application_id, 'CrossDocumentAgent', 'VERIFICATION', 'completed',
             json.dumps({'comparisons': len(comparisons), 'mismatch_count': len(mismatches)}),
             datetime.utcnow().isoformat())
        )

    return {'status': 'completed', 'comparisons': comparisons, 'mismatches': mismatches}
