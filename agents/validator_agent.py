import json
import re
from datetime import datetime
from services.ocr_service import extract_fields_from_file
from database.db import get_db_connection
import os


def validate_date(date_str):
    """Try multiple date formats."""
    if not date_str:
        return False
    formats = ['%d/%m/%Y', '%d-%m-%Y', '%d-%b-%Y', '%Y-%m-%d', '%d %b %Y']
    for fmt in formats:
        try:
            datetime.strptime(date_str.strip(), fmt)
            return True
        except ValueError:
            continue
    return False


def validate_name(name):
    if not name or len(name.strip()) < 2:
        return False, 'Name too short'
    if re.search(r'\d', name):
        return False, 'Name contains digits'
    return True, None


def run(application_id, app):
    """Extract fields from documents and validate them."""
    results = []

    with get_db_connection(app) as conn:
        docs = conn.execute(
            "SELECT * FROM uploaded_documents WHERE application_id=? AND upload_status='quality_checked'",
            (application_id,)
        ).fetchall()

        for doc in docs:
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], doc['stored_filename'])
            fields = extract_fields_from_file(filepath, doc['original_filename'])

            field_issues = []
            for field_name, field_value in fields.items():
                confidence = 0.95 if fields.get('_demo_mode') else 0.80
                conn.execute(
                    """INSERT OR REPLACE INTO extracted_fields
                       (document_id, field_name, field_value, confidence, source)
                       VALUES (?,?,?,?,?)""",
                    (doc['id'], field_name, str(field_value) if field_value else None,
                     confidence, doc['original_filename'])
                )

                if field_name in ('name', 'tenant_name', 'name_new', 'name_old'):
                    ok, err = validate_name(str(field_value) if field_value else '')
                    if not ok:
                        field_issues.append(f"{field_name}: {err}")

                if field_name == 'dob' and field_value:
                    if not validate_date(str(field_value)):
                        field_issues.append(f"dob format unrecognized: {field_value}")

            conn.execute(
                "UPDATE uploaded_documents SET upload_status='extracted' WHERE id=?",
                (doc['id'],)
            )

            result = {
                'document_id': doc['id'],
                'filename': doc['original_filename'],
                'fields_extracted': len(fields),
                'field_issues': field_issues,
                'fields': {k: v for k, v in fields.items() if not k.startswith('_')},
            }
            results.append(result)

            conn.execute(
                """INSERT INTO verification_results (application_id, agent_name, status, result_data)
                   VALUES (?,?,?,?)""",
                (application_id, 'ValidatorAgent',
                 'completed', json.dumps(result))
            )

        conn.execute(
            """INSERT INTO agent_execution_logs (application_id, agent_name, stage, status, log_data, completed_at)
               VALUES (?,?,?,?,?,?)""",
            (application_id, 'ValidatorAgent', 'VERIFICATION', 'completed',
             json.dumps({'documents': len(results)}),
             datetime.utcnow().isoformat())
        )

    return {'status': 'completed', 'results': results}
