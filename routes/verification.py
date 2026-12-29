from flask import Blueprint, jsonify, session, current_app
from routes.auth import login_required
from database.db import get_db_connection

verification_bp = Blueprint('verification', __name__)


@verification_bp.route('/api/applications/<int:app_id>/agent-logs', methods=['GET'])
@login_required
def get_agent_logs(app_id):
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        row = conn.execute(
            "SELECT id FROM applications WHERE id=? AND user_id=?", (app_id, user_id)
        ).fetchone()
        if not row:
            return jsonify({'error': 'Not found'}), 404
        logs = conn.execute(
            "SELECT * FROM agent_execution_logs WHERE application_id=? ORDER BY started_at ASC",
            (app_id,)
        ).fetchall()
    return jsonify([dict(l) for l in logs])
