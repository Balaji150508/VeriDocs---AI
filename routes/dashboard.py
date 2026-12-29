from flask import Blueprint, jsonify, render_template, session
from routes.auth import login_required
from database.db import get_db_connection

dashboard_bp = Blueprint('dashboard', __name__)

SERVICES = [
    {
        'id': 'passport',
        'name': 'Passport',
        'icon': 'passport',
        'description': 'Fresh application, reissue, and change of details',
        'types': ['Fresh Passport', 'Passport Reissue', 'Change Personal Details', 'Address Change'],
        'color': '#1e3a8a',
    },
    {
        'id': 'aadhaar',
        'name': 'Aadhaar',
        'icon': 'id-card',
        'description': 'Enrolment, demographic update, and address update',
        'types': ['New Enrolment', 'Demographic Update', 'Address Update', 'Name Correction'],
        'color': '#4f46e5',
    },
    {
        'id': 'pan',
        'name': 'PAN Card',
        'icon': 'credit-card',
        'description': 'New PAN and corrections to existing PAN',
        'types': ['New PAN', 'Name Correction', 'DOB Correction', 'Address Update'],
        'color': '#7c3aed',
    },
    {
        'id': 'voter',
        'name': 'Voter ID',
        'icon': 'vote-yea',
        'description': 'New registration, corrections, and address shifting',
        'types': ['New Registration', 'Correction', 'Address Shifting', 'Replacement'],
        'color': '#2563eb',
    },
    {
        'id': 'driving_license',
        'name': 'Driving Licence',
        'icon': 'car',
        'description': "Learner's licence, new DL, renewal, and corrections",
        'types': ["Learner's Licence", 'New Driving Licence', 'Renewal', 'Address Change'],
        'color': '#1d4ed8',
    },
]


@dashboard_bp.route('/api/services')
def get_services():
    return jsonify(SERVICES)


@dashboard_bp.route('/api/dashboard')
@login_required
def get_dashboard():
    from flask import current_app
    user_id = session['user_id']
    with get_db_connection(current_app) as conn:
        apps = conn.execute(
            "SELECT * FROM applications WHERE user_id=? ORDER BY updated_at DESC",
            (user_id,)
        ).fetchall()
        app_list = [dict(a) for a in apps]

    summary = {
        'draft': sum(1 for a in app_list if a['status'] == 'draft'),
        'in_progress': sum(1 for a in app_list if a['status'] == 'in_progress'),
        'awaiting_corrections': sum(1 for a in app_list if a['status'] == 'awaiting_corrections'),
        'ready_for_review': sum(1 for a in app_list if a['status'] == 'ready_for_review'),
        'completed': sum(1 for a in app_list if a['status'] == 'completed'),
        'submitted': sum(1 for a in app_list if a['status'] == 'submitted'),
    }

    return jsonify({
        'username': session.get('username'),
        'applications': app_list,
        'summary': summary,
        'services': SERVICES,
    })
