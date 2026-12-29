import json
from datetime import datetime
from database.db import get_db_connection

CORRECTION_MAP = {
    'name_mismatch': {
        'requested_document': 'name_affidavit',
        'instructions': (
            'A name discrepancy has been detected between your documents. '
            'Please upload a Name Affidavit (sworn before a notary) confirming that '
            'both names refer to the same person. The affidavit should state your full '
            'legal name and explain the variation.'
        ),
    },
    'address_mismatch': {
        'requested_document': 'rental_agreement',
        'instructions': (
            'An address continuity discrepancy has been detected. Your address history '
            'shows a gap of more than 180 days. Please upload a document that covers '
            'the missing period — such as a Rental Agreement, Leave & Licence deed, '
            'or other address proof valid for the gap period.'
        ),
    },
    'date_mismatch': {
        'requested_document': 'additional_dob_proof',
        'instructions': (
            'A date-of-birth discrepancy has been detected across your documents. '
            'Please upload an additional proof of date of birth such as a School '
            'Leaving Certificate, Hospital Birth Record, or Affidavit of DOB.'
        ),
    },
}


def run(application_id, app):
    """Generate correction requests for open discrepancies."""
    requests_created = []

    with get_db_connection(app) as conn:
        discrepancies = conn.execute(
            "SELECT * FROM discrepancies WHERE application_id=? AND status='open'",
            (application_id,)
        ).fetchall()

        for disc in discrepancies:
            # Check if correction request already exists
            existing = conn.execute(
                "SELECT id FROM correction_requests WHERE discrepancy_id=? AND status='pending'",
                (disc['id'],)
            ).fetchone()
            if existing:
                requests_created.append({
                    'correction_request_id': existing['id'],
                    'discrepancy_id': disc['id'],
                    'existing': True,
                })
                continue

            info = CORRECTION_MAP.get(disc['discrepancy_type'], {
                'requested_document': 'supporting_document',
                'instructions': 'Please upload a supporting document to resolve this discrepancy.',
            })

            cur = conn.execute(
                """INSERT INTO correction_requests
                   (discrepancy_id, application_id, requested_document, instructions, status)
                   VALUES (?,?,?,?,?)""",
                (disc['id'], application_id,
                 info['requested_document'], info['instructions'], 'pending')
            )
            requests_created.append({
                'correction_request_id': cur.lastrowid,
                'discrepancy_id': disc['id'],
                'requested_document': info['requested_document'],
                'field': disc['field_name'],
            })

        conn.execute(
            """INSERT INTO agent_execution_logs (application_id, agent_name, stage, status, log_data, completed_at)
               VALUES (?,?,?,?,?,?)""",
            (application_id, 'SelfHealingAgent', 'SELF_HEALING', 'completed',
             json.dumps({'correction_requests': len(requests_created)}),
             datetime.utcnow().isoformat())
        )

    return {'status': 'completed', 'correction_requests': requests_created}
