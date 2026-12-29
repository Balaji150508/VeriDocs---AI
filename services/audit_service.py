import json
import hashlib
from datetime import datetime
from database.db import get_db_connection


def log_action(app, application_id, action, details, performed_by='system'):
    with get_db_connection(app) as conn:
        conn.execute(
            "INSERT INTO audit_records (application_id, action, details, performed_by) VALUES (?,?,?,?)",
            (application_id, action, json.dumps(details), performed_by)
        )


def compute_sha256(data):
    if isinstance(data, str):
        data = data.encode()
    return hashlib.sha256(data).hexdigest()


def get_audit_trail(app, application_id):
    with get_db_connection(app) as conn:
        rows = conn.execute(
            "SELECT * FROM audit_records WHERE application_id=? ORDER BY timestamp ASC",
            (application_id,)
        ).fetchall()
    return [dict(r) for r in rows]
