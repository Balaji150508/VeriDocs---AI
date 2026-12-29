import os
import json
import hashlib
from datetime import datetime
from services.ocr_service import extract_fields_from_file, determine_document_type
from database.db import get_db_connection


def run(application_id, app):
    """Ingest uploaded documents: determine type, hash, store metadata."""
    log_entries = []
    results = []

    with get_db_connection(app) as conn:
        docs = conn.execute(
            "SELECT * FROM uploaded_documents WHERE application_id=? AND upload_status='uploaded'",
            (application_id,)
        ).fetchall()

        for doc in docs:
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], doc['stored_filename'])
            entry = {
                'document_id': doc['id'],
                'filename': doc['original_filename'],
                'category': doc['document_category'],
            }

            if not os.path.exists(filepath):
                entry['status'] = 'error'
                entry['error'] = 'File not found'
                log_entries.append(entry)
                conn.execute(
                    "UPDATE uploaded_documents SET upload_status='missing' WHERE id=?",
                    (doc['id'],)
                )
                continue

            # Compute file hash
            sha = hashlib.sha256()
            with open(filepath, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b''):
                    sha.update(chunk)
            file_hash = sha.hexdigest()
            file_size = os.path.getsize(filepath)

            # Determine document type from filename/content
            doc_type = determine_document_type(doc['original_filename'], filepath)

            conn.execute(
                "UPDATE uploaded_documents SET file_hash=?, file_size=?, upload_status='ingested' WHERE id=?",
                (file_hash, file_size, doc['id'])
            )

            entry['status'] = 'ingested'
            entry['doc_type'] = doc_type
            entry['file_hash'] = file_hash
            entry['file_size'] = file_size
            log_entries.append(entry)
            results.append({'document_id': doc['id'], 'doc_type': doc_type, 'hash': file_hash})

        # Log execution
        conn.execute(
            """INSERT INTO agent_execution_logs (application_id, agent_name, stage, status, log_data, completed_at)
               VALUES (?,?,?,?,?,?)""",
            (application_id, 'IngestAgent', 'PARSING', 'completed',
             json.dumps({'documents_processed': len(results), 'entries': log_entries}),
             datetime.utcnow().isoformat())
        )

    return {'status': 'completed', 'documents': results, 'log': log_entries}
