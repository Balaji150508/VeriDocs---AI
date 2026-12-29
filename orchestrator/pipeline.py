import json
from datetime import datetime
from orchestrator.state_machine import PipelineState, ApplicationState
from database.db import get_db_connection
import agents.ingest_agent as ingest_agent
import agents.document_quality_agent as quality_agent
import agents.validator_agent as validator_agent
import agents.cross_document_agent as cross_agent
import agents.discrepancy_agent as discrepancy_agent
import agents.self_healing_agent as self_healing_agent
import agents.autofill_agent as autofill_agent
import agents.gateway_agent as gateway_agent
import agents.receipt_agent as receipt_agent


def _update_stage(app, application_id, stage, status='in_progress'):
    stage_val = stage.value if hasattr(stage, 'value') else stage
    with get_db_connection(app) as conn:
        conn.execute(
            "UPDATE applications SET pipeline_stage=?, status=?, updated_at=? WHERE id=?",
            (stage_val, status, datetime.utcnow().isoformat(), application_id)
        )


def run_pipeline(application_id, app):
    """Run the full pipeline from INTAKE."""
    log = []

    def step(name, fn, stage_enum):
        _update_stage(app, application_id, stage_enum)
        try:
            result = fn(application_id, app)
            log.append({'agent': name, 'status': 'ok'})
            return result
        except Exception as e:
            log.append({'agent': name, 'status': 'error', 'error': str(e)})
            _update_stage(app, application_id, PipelineState.FAILED, 'failed')
            raise

    # Reset doc statuses so pipeline processes them fresh
    with get_db_connection(app) as conn:
        conn.execute(
            "UPDATE uploaded_documents SET upload_status='uploaded' WHERE application_id=? AND upload_status NOT IN ('missing')",
            (application_id,)
        )

    step('IngestAgent', ingest_agent.run, PipelineState.PARSING)
    step('DocumentQualityAgent', quality_agent.run, PipelineState.DOCUMENT_QUALITY_CHECK)
    step('ValidatorAgent', validator_agent.run, PipelineState.VERIFICATION)
    step('CrossDocumentAgent', cross_agent.run, PipelineState.VERIFICATION)

    _update_stage(app, application_id, PipelineState.DISCREPANCY_DETECTION)
    disc_result = discrepancy_agent.run(application_id, app)
    log.append({'agent': 'DiscrepancyAgent', 'status': 'ok'})

    if disc_result.get('count', 0) > 0:
        step('SelfHealingAgent', self_healing_agent.run, PipelineState.SELF_HEALING)
        _update_stage(app, application_id, PipelineState.AWAITING_USER_INPUT, 'awaiting_corrections')
        return {
            'status': 'awaiting_corrections',
            'stage': PipelineState.AWAITING_USER_INPUT.value,
            'discrepancies': disc_result.get('discrepancies', []),
            'log': log,
        }

    return _continue_after_corrections(application_id, app, log)


def run_revalidation(application_id, app):
    """Re-run cross-document checks after correction documents uploaded."""
    log = []

    def step(name, fn, stage_enum):
        _update_stage(app, application_id, stage_enum)
        try:
            result = fn(application_id, app)
            log.append({'agent': name, 'status': 'ok'})
            return result
        except Exception as e:
            log.append({'agent': name, 'status': 'error', 'error': str(e)})
            raise

    # Reset ALL docs to 'uploaded' so newly uploaded correction docs get processed
    with get_db_connection(app) as conn:
        conn.execute(
            "UPDATE uploaded_documents SET upload_status='uploaded' WHERE application_id=? AND upload_status NOT IN ('missing')",
            (application_id,)
        )

    _update_stage(app, application_id, PipelineState.REVALIDATION)
    step('IngestAgent', ingest_agent.run, PipelineState.REVALIDATION)
    step('DocumentQualityAgent', quality_agent.run, PipelineState.REVALIDATION)
    step('ValidatorAgent', validator_agent.run, PipelineState.REVALIDATION)
    step('CrossDocumentAgent', cross_agent.run, PipelineState.REVALIDATION)

    _update_stage(app, application_id, PipelineState.DISCREPANCY_DETECTION)
    disc_result = discrepancy_agent.run(application_id, app)
    log.append({'agent': 'DiscrepancyAgent', 'status': 'ok'})

    # Check DB for any remaining open discrepancies
    with get_db_connection(app) as conn:
        open_count = conn.execute(
            "SELECT COUNT(*) as cnt FROM discrepancies WHERE application_id=? AND status='open'",
            (application_id,)
        ).fetchone()['cnt']

    if open_count > 0:
        step('SelfHealingAgent', self_healing_agent.run, PipelineState.SELF_HEALING)
        _update_stage(app, application_id, PipelineState.AWAITING_USER_INPUT, 'awaiting_corrections')
        return {
            'status': 'awaiting_corrections',
            'stage': PipelineState.AWAITING_USER_INPUT.value,
            'open_discrepancies': open_count,
            'log': log,
        }

    return _continue_after_corrections(application_id, app, log)


def _continue_after_corrections(application_id, app, log=None):
    if log is None:
        log = []

    def step(name, fn, stage_enum):
        _update_stage(app, application_id, stage_enum)
        try:
            result = fn(application_id, app)
            log.append({'agent': name, 'status': 'ok', 'result': result})
            return result
        except Exception as e:
            log.append({'agent': name, 'status': 'error', 'error': str(e)})
            raise

    autofill_result = step('AutofillAgent', autofill_agent.run, PipelineState.FORM_AUTOFILL)
    _update_stage(app, application_id, PipelineState.FINAL_REVIEW, 'ready_for_review')

    return {
        'status': 'ready_for_review',
        'stage': PipelineState.FINAL_REVIEW.value,
        'autofill': autofill_result,
        'log': log,
    }


def run_submission(application_id, app):
    """Run gateway submission and receipt generation."""
    _update_stage(app, application_id, PipelineState.SUBMISSION)
    gw_result = gateway_agent.run(application_id, app)

    _update_stage(app, application_id, PipelineState.RECEIPT)
    receipt_result = receipt_agent.run(application_id, app)

    _update_stage(app, application_id, PipelineState.COMPLETED, 'completed')

    return {
        'status': 'completed',
        'gateway': gw_result,
        'receipt': receipt_result,
    }
