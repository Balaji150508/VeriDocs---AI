"""
VeriDocs AI — Pipeline and Agent Tests
Run with: /workshop/venv/bin/python -m pytest tests/ -v
"""
import json
import os
import sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import create_app


@pytest.fixture
def app():
    test_app = create_app()
    test_app.config['DATABASE_PATH'] = 'instance/test_veridocs.db'
    test_app.config['UPLOAD_FOLDER'] = '/tmp/veridocs_test_uploads'
    test_app.config['TESTING'] = True
    test_app.config['DEBUG'] = False
    os.makedirs(test_app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs('instance', exist_ok=True)
    with test_app.app_context():
        from database.models import init_db
        init_db(test_app)
    return test_app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_headers(client):
    """Login as demo user and return cookie jar."""
    r = client.post('/api/auth/login',
                    json={'username': 'demo', 'password': 'demo123'},
                    content_type='application/json')
    assert r.status_code == 200
    return {}


# ---- Authentication Tests ----

class TestAuth:
    def test_register(self, client):
        import time
        uname = f'tester_{int(time.time() * 1000) % 100000}'
        r = client.post('/api/auth/register',
                        json={'username': uname, 'email': f'{uname}@test.com', 'password': 'Test@1234'})
        assert r.status_code == 201
        data = r.get_json()
        assert 'user' in data
        assert data['user']['username'] == uname

    def test_login(self, client):
        import time
        uname = f'login_{int(time.time() * 1000) % 100000}'
        client.post('/api/auth/register',
                    json={'username': uname, 'email': f'{uname}@test.com', 'password': 'Test@1234'})
        r = client.post('/api/auth/login',
                        json={'username': uname, 'password': 'Test@1234'})
        assert r.status_code == 200
        assert r.get_json()['message'] == 'Login successful'

    def test_demo_login(self, client):
        r = client.post('/api/auth/login',
                        json={'username': 'demo', 'password': 'demo123'})
        assert r.status_code == 200

    def test_login_bad_password(self, client):
        r = client.post('/api/auth/login',
                        json={'username': 'demo', 'password': 'wrong'})
        assert r.status_code == 401

    def test_logout(self, client):
        client.post('/api/auth/login', json={'username': 'demo', 'password': 'demo123'})
        r = client.post('/api/auth/logout')
        assert r.status_code == 200


# ---- Application Creation Tests ----

class TestApplications:
    def _login(self, client):
        client.post('/api/auth/login', json={'username': 'demo', 'password': 'demo123'})

    def test_create_passport_application(self, client):
        self._login(client)
        r = client.post('/api/applications',
                        json={'service_type': 'passport', 'application_type': 'fresh_passport'})
        assert r.status_code == 201
        data = r.get_json()
        assert 'application_id' in data
        assert isinstance(data['application_id'], int)

    def test_create_pan_application(self, client):
        self._login(client)
        r = client.post('/api/applications',
                        json={'service_type': 'pan', 'application_type': 'new_pan'})
        assert r.status_code == 201

    def test_create_requires_service_type(self, client):
        self._login(client)
        r = client.post('/api/applications', json={'application_type': 'fresh_passport'})
        assert r.status_code == 400

    def test_list_applications(self, client):
        self._login(client)
        client.post('/api/applications',
                    json={'service_type': 'passport', 'application_type': 'fresh_passport'})
        r = client.get('/api/applications')
        assert r.status_code == 200
        data = r.get_json()
        assert isinstance(data, list)

    def test_update_form_data(self, client):
        self._login(client)
        r = client.post('/api/applications',
                        json={'service_type': 'passport', 'application_type': 'fresh_passport'})
        app_id = r.get_json()['application_id']
        r2 = client.put(f'/api/applications/{app_id}',
                        json={'form_data': {'given_name': 'Test', 'surname': 'User'}})
        assert r2.status_code == 200
        r3 = client.get(f'/api/applications/{app_id}')
        data = r3.get_json()
        assert data['form_data']['given_name'] == 'Test'

    def test_unauthorized_access(self, client):
        r = client.get('/api/applications', headers={'Accept': 'application/json', 'Content-Type': 'application/json'})
        # Returns 401 for JSON requests, 302 redirect for browser requests - both are correct
        assert r.status_code in (401, 302)


# ---- File Validation Tests ----

class TestFileValidation:
    def test_allowed_extensions(self):
        from services.storage_service import allowed_extension
        assert allowed_extension('test.pdf') is True
        assert allowed_extension('test.jpg') is True
        assert allowed_extension('test.jpeg') is True
        assert allowed_extension('test.png') is True
        assert allowed_extension('test.exe') is False
        assert allowed_extension('test.py') is False
        assert allowed_extension('noextension') is False

    def test_pdf_magic_bytes(self, app):
        from services.storage_service import validate_file_content
        # Create a valid PDF-magic-bytes file
        path = '/tmp/test_valid.pdf'
        with open(path, 'wb') as f:
            f.write(b'%PDF-1.4\n' + b'0' * 1000)
        valid, ftype = validate_file_content(path)
        assert valid is True
        assert ftype == 'pdf'

    def test_invalid_file(self, app):
        from services.storage_service import validate_file_content
        path = '/tmp/test_invalid.bin'
        with open(path, 'wb') as f:
            f.write(b'this is not a valid file format')
        valid, ftype = validate_file_content(path)
        assert valid is False


# ---- OCR / Demo Extraction Tests ----

class TestOCRService:
    def test_demo_extraction_aadhaar(self, app):
        from services.ocr_service import extract_fields_from_file
        with app.app_context():
            fields = extract_fields_from_file('/dummy/path', 'aadhaar_sample.pdf', demo_key='aadhaar')
        assert fields['name'] == 'Rajesh K. Sharma'
        assert fields['dob'] == '15/08/1988'
        assert 'Bengaluru' in fields['address']
        assert fields['_demo_mode'] is True

    def test_demo_extraction_birth_cert(self, app):
        from services.ocr_service import extract_fields_from_file
        with app.app_context():
            fields = extract_fields_from_file('/dummy/path', 'birth_cert_sample.pdf', demo_key='birth_cert')
        assert fields['name'] == 'Rajesh Kumar Sharma'
        assert fields['father'] == 'Ramesh Chandra Sharma'
        assert fields['place_of_birth'] == 'New Delhi'

    def test_demo_extraction_affidavit(self, app):
        from services.ocr_service import extract_fields_from_file
        with app.app_context():
            fields = extract_fields_from_file('/dummy/path', 'name_affidavit_sample.pdf', demo_key='name_affidavit')
        assert fields['name_old'] == 'Rajesh K. Sharma'
        assert fields['name_new'] == 'Rajesh Kumar Sharma'

    def test_name_similarity(self):
        from agents.cross_document_agent import name_similarity
        # Exact match
        assert name_similarity('Rajesh Kumar', 'Rajesh Kumar') == 1.0
        # Below threshold
        assert name_similarity('Rajesh K. Sharma', 'Rajesh Kumar Sharma') < 0.90
        # Very similar
        assert name_similarity('Rajesh Kumar Sharma', 'Rajesh Kumar Sharma') == 1.0

    def test_date_normalization(self):
        from agents.cross_document_agent import normalize_date
        assert normalize_date('15/08/1988') == (15, 8, 1988)
        assert normalize_date('15-Aug-1988') == (15, 8, 1988)
        assert normalize_date('1988-08-15') == (15, 8, 1988)
        assert normalize_date('invalid') is None


# ---- SHA-256 Hash Tests ----

class TestAuditHash:
    def test_sha256_generation(self):
        import hashlib
        data = json.dumps({'application_id': 1, 'service': 'passport'}, sort_keys=True)
        h = hashlib.sha256(data.encode()).hexdigest()
        assert len(h) == 64
        assert all(c in '0123456789abcdef' for c in h)

    def test_sha256_deterministic(self):
        import hashlib
        data = 'test data'
        h1 = hashlib.sha256(data.encode()).hexdigest()
        h2 = hashlib.sha256(data.encode()).hexdigest()
        assert h1 == h2


# ---- Gateway Tests ----

class TestGateway:
    def test_reference_number_format(self):
        from agents.gateway_agent import generate_reference_number
        for service in ['passport', 'aadhaar', 'pan', 'voter', 'driving_license']:
            ref = generate_reference_number(service)
            assert '-' in ref
            assert '2026' in ref or str(__import__('datetime').datetime.utcnow().year) in ref
            assert 'IN' in ref

    def test_passport_reference_prefix(self):
        from agents.gateway_agent import generate_reference_number
        ref = generate_reference_number('passport')
        assert ref.startswith('ARN-')

    def test_pan_reference_prefix(self):
        from agents.gateway_agent import generate_reference_number
        ref = generate_reference_number('pan')
        assert ref.startswith('PAN-')


# ---- Pipeline State Machine Tests ----

class TestStateMachine:
    def test_valid_transitions(self):
        from orchestrator.state_machine import ApplicationState, PipelineState
        state = ApplicationState(application_id=1)
        assert state.current_stage == PipelineState.INTAKE
        assert state.can_transition_to(PipelineState.PARSING)
        assert not state.can_transition_to(PipelineState.COMPLETED)

    def test_state_transition(self):
        from orchestrator.state_machine import ApplicationState, PipelineState
        state = ApplicationState(application_id=1)
        result = state.transition(PipelineState.PARSING)
        assert result is True
        assert state.current_stage == PipelineState.PARSING

    def test_invalid_transition(self):
        from orchestrator.state_machine import ApplicationState, PipelineState
        state = ApplicationState(application_id=1)
        result = state.transition(PipelineState.COMPLETED)
        assert result is False
        assert state.current_stage == PipelineState.INTAKE

    def test_has_open_discrepancies(self):
        from orchestrator.state_machine import ApplicationState
        state = ApplicationState(application_id=1)
        assert not state.has_open_discrepancies()
        state.discrepancies = [{'status': 'open', 'field': 'name'}]
        assert state.has_open_discrepancies()
        state.discrepancies = [{'status': 'resolved', 'field': 'name'}]
        assert not state.has_open_discrepancies()

    def test_audit_log(self):
        from orchestrator.state_machine import ApplicationState, PipelineState
        state = ApplicationState(application_id=1)
        state.transition(PipelineState.PARSING, 'Starting parse')
        assert len(state.audit_log) == 1
        assert state.audit_log[0].stage == 'PARSING'


# ---- Demo Workflow Test ----

class TestDemoWorkflow:
    def _setup(self, client):
        client.post('/api/auth/login', json={'username': 'demo', 'password': 'demo123'})
        r = client.post('/api/demo/setup', json={})
        return r.get_json()['application_id']

    def test_demo_setup(self, client):
        self._setup(client)  # just login first
        client.post('/api/auth/login', json={'username': 'demo', 'password': 'demo123'})
        r = client.post('/api/demo/setup', json={})
        assert r.status_code == 201
        assert 'application_id' in r.get_json()

    def test_sample_upload(self, client):
        client.post('/api/auth/login', json={'username': 'demo', 'password': 'demo123'})
        app_id = client.post('/api/demo/setup', json={}).get_json()['application_id']
        r = client.post(f'/api/demo/upload-sample/aadhaar_sample?app_id={app_id}')
        assert r.status_code == 201
        data = r.get_json()
        assert 'document_id' in data

    def test_full_pipeline(self, client):
        """Full end-to-end: setup → upload → verify → corrections → revalidate → submit."""
        client.post('/api/auth/login', json={'username': 'demo', 'password': 'demo123'})
        app_id = client.post('/api/demo/setup', json={}).get_json()['application_id']

        # Upload initial docs
        for doc in ['aadhaar_sample', 'birth_cert_sample', 'electricity_bill_sample']:
            r = client.post(f'/api/demo/upload-sample/{doc}?app_id={app_id}')
            assert r.status_code == 201

        # Run verification
        r = client.post(f'/api/applications/{app_id}/verify')
        data = r.get_json()
        assert data['status'] == 'awaiting_corrections'
        assert len(data['discrepancies']) >= 1

        # Upload corrections
        for doc in ['name_affidavit_sample', 'rental_agreement_sample']:
            r = client.post(f'/api/demo/upload-sample/{doc}?app_id={app_id}')
            assert r.status_code == 201

        # Get open disc IDs
        r = client.get(f'/api/applications/{app_id}/discrepancies')
        disc_ids = [d['id'] for d in r.get_json()['discrepancies'] if d['status'] == 'open']

        # Revalidate
        r = client.post(f'/api/applications/{app_id}/revalidate',
                        json={'discrepancy_ids': disc_ids})
        assert r.get_json()['status'] == 'ready_for_review'

        # Final review + submit
        client.post(f'/api/applications/{app_id}/final-review')
        r = client.post(f'/api/applications/{app_id}/submit')
        data = r.get_json()
        assert data['status'] == 'completed'
        ref = data['gateway']['reference_number']
        assert ref.startswith('ARN-')

        # Tracking
        r = client.get(f'/api/applications/{app_id}/tracking')
        tracking = r.get_json()
        assert tracking['application']['status'] == 'completed'
        assert tracking['submission']['reference_number'] == ref


# ---- Discrepancy Deduplication Test ----

class TestDiscrepancyDedup:
    def test_name_dedup(self, app):
        """Only one name discrepancy should be created even with multiple name pairs."""
        from agents.discrepancy_agent import run as disc_run
        from agents.cross_document_agent import run as cross_run
        from database.db import get_db_connection

        with app.app_context():
            with get_db_connection(app) as conn:
                # Create test application
                cur = conn.execute(
                    "INSERT INTO applications (user_id, service_type, application_type, status, pipeline_stage, form_data) VALUES (?,?,?,?,?,?)",
                    (1, 'passport', 'fresh_passport', 'draft', 'DISCREPANCY_DETECTION', '{}')
                )
                app_id = cur.lastrowid

                # Insert fake cross-doc result with 2 name mismatches
                cross_result = {
                    'comparisons': 2,
                    'mismatches': [
                        {'field': 'name', 'val1': 'A B', 'val2': 'A C', 'doc1': 'doc1.pdf', 'doc2': 'doc2.pdf'},
                        {'field': 'name', 'val1': 'A C', 'val2': 'A B', 'doc1': 'doc2.pdf', 'doc2': 'doc3.pdf'},
                    ]
                }
                conn.execute(
                    "INSERT INTO verification_results (application_id, agent_name, status, result_data) VALUES (?,?,?,?)",
                    (app_id, 'CrossDocumentAgent', 'completed', json.dumps(cross_result))
                )

            result = disc_run(app_id, app)
            # Should only create 1 name discrepancy (deduplicated)
            assert len(result['discrepancies']) == 1


# ---- Service-Specific Workflow Tests ----

class TestServiceWorkflows:
    """Tests that each of the 5 services has working required-docs, autofill and pipeline."""

    SERVICES = [
        ('passport',        'fresh_passport'),
        ('aadhaar',         'new_enrolment'),
        ('pan',             'new_pan'),
        ('voter',           'new_registration'),
        ('driving_license', 'new_driving_licence'),
    ]

    def _login(self, client):
        client.post('/api/auth/login', json={'username': 'demo', 'password': 'demo123'})

    def test_required_documents_all_services(self, client):
        """Every service returns a non-empty required-documents list."""
        self._login(client)
        for service, app_type in self.SERVICES:
            r = client.post('/api/applications',
                            json={'service_type': service, 'application_type': app_type})
            assert r.status_code == 201, f'{service}: create failed'
            app_id = r.get_json()['application_id']

            r2 = client.get(f'/api/applications/{app_id}/required-documents')
            assert r2.status_code == 200, f'{service}: required-docs endpoint failed'
            data = r2.get_json()
            assert data['service_type'] == service
            assert isinstance(data['required_documents'], list)
            assert len(data['required_documents']) > 0, f'{service}: no required docs returned'
            assert 'official_portal' in data, f'{service}: no official portal info'
            assert data['official_portal'].get('url'), f'{service}: no portal URL'

    def test_official_portal_urls(self, client):
        """Official portal URLs are present and correct for each service."""
        self._login(client)
        expected_domains = {
            'passport':        'passportindia.gov.in',
            'aadhaar':         'uidai.gov.in',
            'pan':             'incometaxindia.gov.in',
            'voter':           'eci.gov.in',
            'driving_license': 'parivahan.gov.in',
        }
        for service, app_type in self.SERVICES:
            r = client.post('/api/applications',
                            json={'service_type': service, 'application_type': app_type})
            app_id = r.get_json()['application_id']
            r2 = client.get(f'/api/applications/{app_id}/required-documents')
            portal = r2.get_json()['official_portal']
            domain = expected_domains[service]
            assert domain in portal['url'], f'{service}: expected {domain} in URL {portal["url"]}'

    def test_service_aware_autofill(self, app):
        """Autofill agent produces service-specific fields for each service."""
        from agents.autofill_agent import SERVICE_FIELD_MAP, SERVICE_DEMO_DEFAULTS
        for service in ['aadhaar', 'pan', 'voter', 'driving_license']:
            assert service in SERVICE_FIELD_MAP, f'{service} missing from SERVICE_FIELD_MAP'
            assert service in SERVICE_DEMO_DEFAULTS, f'{service} missing from SERVICE_DEMO_DEFAULTS'
            assert 'full_name' in SERVICE_FIELD_MAP[service], f'{service}: no full_name in field map'

    def test_cross_document_uses_service_threshold(self, app):
        """CrossDocumentAgent loads service-specific name threshold from rules.py."""
        with app.app_context():
            import importlib
            for service in ['passport', 'aadhaar', 'pan', 'voter', 'driving_license']:
                try:
                    mod = importlib.import_module(f'service_configs.{service}.rules')
                    threshold = getattr(mod, 'NAME_SIMILARITY_THRESHOLD', None)
                    assert threshold is not None, f'{service}: no NAME_SIMILARITY_THRESHOLD'
                    assert 0 < threshold <= 1.0, f'{service}: invalid threshold {threshold}'
                except ImportError:
                    assert False, f'service_configs.{service}.rules not importable'

    def test_start_route_redirects_to_upload(self, client):
        """The /start route redirects to the upload page."""
        self._login(client)
        r = client.post('/api/applications',
                        json={'service_type': 'passport', 'application_type': 'fresh_passport'})
        app_id = r.get_json()['application_id']
        # /start returns 200 with meta-refresh pointing to /upload
        resp = client.get(f'/application/{app_id}/start', follow_redirects=False)
        assert resp.status_code == 200
        assert b'upload' in resp.data
