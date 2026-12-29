import json
from datetime import datetime
from database.db import get_db_connection


def run(application_id, app):
    """Create Discrepancy records from cross-document mismatches."""
    created = []

    with get_db_connection(app) as conn:
        # Get latest cross-document result
        row = conn.execute(
            """SELECT result_data FROM verification_results
               WHERE application_id=? AND agent_name='CrossDocumentAgent'
               ORDER BY id DESC LIMIT 1""",
            (application_id,)
        ).fetchone()

        if not row:
            return {'status': 'no_data', 'discrepancies': []}

        data = json.loads(row['result_data'])
        mismatches = data.get('mismatches', [])

        # Deduplicate: only one discrepancy per field_name (the first detected)
        seen_fields = set()
        for m in mismatches:
            # Normalize key: use frozenset so (A vs B) == (B vs A) for same field
            field = m['field']
            val_key = frozenset([m.get('val1', ''), m.get('val2', '')])
            key = (field, val_key)
            if key in seen_fields:
                continue
            # For name fields, also skip if we already have any name discrepancy
            if field == 'name' and 'name' in seen_fields:
                continue
            seen_fields.add(field)
            seen_fields.add(key)

            # Check if already recorded
            existing = conn.execute(
                """SELECT id FROM discrepancies
                   WHERE application_id=? AND field_name=? AND status='open'""",
                (application_id, m['field'])
            ).fetchone()
            if existing:
                continue

            discrepancy_type = 'name_mismatch' if m['field'] == 'name' else \
                               'address_mismatch' if m['field'] == 'address' else \
                               'date_mismatch'

            severity = 'high' if discrepancy_type in ('name_mismatch', 'date_mismatch') else 'medium'

            cur = conn.execute(
                """INSERT INTO discrepancies
                   (application_id, field_name, doc1_value, doc2_value, discrepancy_type, severity, status)
                   VALUES (?,?,?,?,?,?,?)""",
                (application_id, m['field'], m.get('val1'), m.get('val2'),
                 discrepancy_type, severity, 'open')
            )
            created.append({
                'id': cur.lastrowid,
                'field': m['field'],
                'type': discrepancy_type,
                'severity': severity,
                'val1': m.get('val1'),
                'val2': m.get('val2'),
                'doc1': m.get('doc1'),
                'doc2': m.get('doc2'),
            })

        conn.execute(
            """INSERT INTO agent_execution_logs (application_id, agent_name, stage, status, log_data, completed_at)
               VALUES (?,?,?,?,?,?)""",
            (application_id, 'DiscrepancyAgent', 'DISCREPANCY_DETECTION', 'completed',
             json.dumps({'discrepancies_found': len(created)}),
             datetime.utcnow().isoformat())
        )

    return {'status': 'completed', 'discrepancies': created, 'count': len(created)}
