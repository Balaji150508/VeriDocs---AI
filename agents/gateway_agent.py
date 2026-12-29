import json
import random
import string
import hashlib
from datetime import datetime
from database.db import get_db_connection

PREFIX_MAP = {
    'passport': 'ARN',
    'aadhaar': 'ADHR',
    'pan': 'PAN',
    'voter': 'VOTER',
    'driving_license': 'DL',
}

GATEWAY_URLS = {
    'passport': 'https://sim-gateway.passportindia.gov.in/submit',
    'aadhaar': 'https://sim-gateway.uidai.gov.in/submit',
    'pan': 'https://sim-gateway.incometax.gov.in/submit',
    'voter': 'https://sim-gateway.eci.gov.in/submit',
    'driving_license': 'https://sim-gateway.parivahan.gov.in/submit',
}


def generate_reference_number(service_type):
    year = datetime.utcnow().year
    prefix = PREFIX_MAP.get(service_type, 'REF')
    suffix = ''.join(random.choices(string.digits, k=4))
    return f"{prefix}-{year}-IN-{suffix}"


def run(application_id, app):
    """Simulate gateway submission and generate ARN."""
    with get_db_connection(app) as conn:
        app_row = conn.execute("SELECT * FROM applications WHERE id=?", (application_id,)).fetchone()
        if not app_row:
            return {'status': 'error', 'message': 'Application not found'}

        service_type = app_row['service_type']
        form_data = json.loads(app_row['form_data'] or '{}')

        ref_num = generate_reference_number(service_type)

        # Create audit hash
        payload = json.dumps({
            'application_id': application_id,
            'service_type': service_type,
            'reference_number': ref_num,
            'submitted_at': datetime.utcnow().isoformat(),
            'form_data_hash': hashlib.sha256(json.dumps(form_data, sort_keys=True).encode()).hexdigest(),
        }, sort_keys=True)
        audit_hash = hashlib.sha256(payload.encode()).hexdigest()

        gateway_response = {
            'status': 'accepted',
            'reference_number': ref_num,
            'gateway_url': GATEWAY_URLS.get(service_type, 'https://sim-gateway.veridocs.ai/submit'),
            'audit_hash': audit_hash,
            'submitted_at': datetime.utcnow().isoformat(),
            'gateway_message': f'Application received by simulated {service_type.title()} gateway. '
                               f'This is a demonstration reference — not an official government application number.',
            'estimated_processing': '15-30 working days (simulated)',
        }

        conn.execute(
            """INSERT INTO submission_records
               (application_id, service_type, reference_number, gateway_response, status)
               VALUES (?,?,?,?,?)""",
            (application_id, service_type, ref_num, json.dumps(gateway_response), 'submitted')
        )

        conn.execute(
            "UPDATE applications SET status='submitted', pipeline_stage='RECEIPT', updated_at=? WHERE id=?",
            (datetime.utcnow().isoformat(), application_id)
        )

        conn.execute(
            """INSERT INTO agent_execution_logs (application_id, agent_name, stage, status, log_data, completed_at)
               VALUES (?,?,?,?,?,?)""",
            (application_id, 'GatewayAgent', 'SUBMISSION', 'completed',
             json.dumps({'reference_number': ref_num, 'audit_hash': audit_hash}),
             datetime.utcnow().isoformat())
        )

        conn.execute(
            """INSERT INTO audit_records (application_id, action, details, performed_by)
               VALUES (?,?,?,?)""",
            (application_id, 'GATEWAY_SUBMISSION',
             json.dumps({'reference_number': ref_num, 'audit_hash': audit_hash}),
             'GatewayAgent')
        )

    return {'status': 'submitted', 'reference_number': ref_num, 'gateway_response': gateway_response}
