import os
import json
from datetime import datetime
from database.db import get_db_connection


MAGIC_BYTES = {
    b'\x25\x50\x44\x46': 'pdf',
    b'\xff\xd8\xff': 'jpeg',
    b'\x89\x50\x4e\x47': 'png',
}


def check_magic_bytes(filepath):
    try:
        with open(filepath, 'rb') as f:
            header = f.read(8)
        for magic, ftype in MAGIC_BYTES.items():
            if header[:len(magic)] == magic:
                return ftype, True
        return 'unknown', False
    except Exception:
        return 'unknown', False


def run(application_id, app):
    """Check quality of each uploaded document."""
    results = []

    with get_db_connection(app) as conn:
        docs = conn.execute(
            "SELECT * FROM uploaded_documents WHERE application_id=? AND upload_status='ingested'",
            (application_id,)
        ).fetchall()

        for doc in docs:
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], doc['stored_filename'])
            issues = []
            score = 100

            if not os.path.exists(filepath):
                issues.append('File missing')
                score = 0
            else:
                ftype, valid_magic = check_magic_bytes(filepath)
                if not valid_magic:
                    issues.append('File format could not be verified')
                    score -= 20

                file_size = os.path.getsize(filepath)
                if file_size < 1024:
                    issues.append('File appears too small (< 1KB)')
                    score -= 30
                elif file_size > 15 * 1024 * 1024:
                    issues.append('File exceeds recommended size')
                    score -= 10

            quality_status = 'good' if score >= 70 else ('acceptable' if score >= 40 else 'poor')

            result = {
                'document_id': doc['id'],
                'filename': doc['original_filename'],
                'quality_score': max(0, score),
                'quality_status': quality_status,
                'issues': issues,
            }
            results.append(result)

            conn.execute(
                """INSERT INTO verification_results (application_id, agent_name, status, result_data)
                   VALUES (?,?,?,?)""",
                (application_id, 'DocumentQualityAgent',
                 quality_status, json.dumps(result))
            )

            if score > 0:
                conn.execute(
                    "UPDATE uploaded_documents SET upload_status='quality_checked' WHERE id=?",
                    (doc['id'],)
                )

        conn.execute(
            """INSERT INTO agent_execution_logs (application_id, agent_name, stage, status, log_data, completed_at)
               VALUES (?,?,?,?,?,?)""",
            (application_id, 'DocumentQualityAgent', 'DOCUMENT_QUALITY_CHECK', 'completed',
             json.dumps({'checked': len(results)}),
             datetime.utcnow().isoformat())
        )

    return {'status': 'completed', 'results': results}
