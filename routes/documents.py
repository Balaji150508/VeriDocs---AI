from flask import Blueprint, jsonify, session, current_app
from routes.auth import login_required
from database.db import get_db_connection

docs_bp = Blueprint('documents', __name__)


@docs_bp.route('/api/documents/<int:doc_id>/fields', methods=['GET'])
@login_required
def get_document_fields(doc_id):
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        doc = conn.execute(
            """SELECT ud.*, a.user_id FROM uploaded_documents ud
               JOIN applications a ON ud.application_id = a.id
               WHERE ud.id=?""",
            (doc_id,)
        ).fetchone()
        if not doc or doc['user_id'] != user_id:
            return jsonify({'error': 'Not found'}), 404
        fields = conn.execute(
            "SELECT * FROM extracted_fields WHERE document_id=?", (doc_id,)
        ).fetchall()
    return jsonify([dict(f) for f in fields])
