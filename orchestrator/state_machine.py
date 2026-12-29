from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class PipelineState(str, Enum):
    INTAKE = 'INTAKE'
    PARSING = 'PARSING'
    DOCUMENT_QUALITY_CHECK = 'DOCUMENT_QUALITY_CHECK'
    VERIFICATION = 'VERIFICATION'
    DISCREPANCY_DETECTION = 'DISCREPANCY_DETECTION'
    SELF_HEALING = 'SELF_HEALING'
    AWAITING_USER_INPUT = 'AWAITING_USER_INPUT'
    REVALIDATION = 'REVALIDATION'
    FORM_AUTOFILL = 'FORM_AUTOFILL'
    FINAL_REVIEW = 'FINAL_REVIEW'
    SUBMISSION = 'SUBMISSION'
    RECEIPT = 'RECEIPT'
    COMPLETED = 'COMPLETED'
    FAILED = 'FAILED'


VALID_TRANSITIONS = {
    PipelineState.INTAKE: [PipelineState.PARSING, PipelineState.FAILED],
    PipelineState.PARSING: [PipelineState.DOCUMENT_QUALITY_CHECK, PipelineState.FAILED],
    PipelineState.DOCUMENT_QUALITY_CHECK: [PipelineState.VERIFICATION, PipelineState.FAILED],
    PipelineState.VERIFICATION: [PipelineState.DISCREPANCY_DETECTION, PipelineState.FAILED],
    PipelineState.DISCREPANCY_DETECTION: [
        PipelineState.SELF_HEALING, PipelineState.FORM_AUTOFILL, PipelineState.FAILED
    ],
    PipelineState.SELF_HEALING: [PipelineState.AWAITING_USER_INPUT, PipelineState.FAILED],
    PipelineState.AWAITING_USER_INPUT: [PipelineState.REVALIDATION, PipelineState.FAILED],
    PipelineState.REVALIDATION: [
        PipelineState.DISCREPANCY_DETECTION, PipelineState.FORM_AUTOFILL, PipelineState.FAILED
    ],
    PipelineState.FORM_AUTOFILL: [PipelineState.FINAL_REVIEW, PipelineState.FAILED],
    PipelineState.FINAL_REVIEW: [PipelineState.SUBMISSION, PipelineState.FAILED],
    PipelineState.SUBMISSION: [PipelineState.RECEIPT, PipelineState.FAILED],
    PipelineState.RECEIPT: [PipelineState.COMPLETED, PipelineState.FAILED],
    PipelineState.COMPLETED: [],
    PipelineState.FAILED: [],
}


class AuditEntry(BaseModel):
    stage: str
    status: str
    message: str
    timestamp: str


class ApplicationState(BaseModel):
    application_id: int
    current_stage: PipelineState = PipelineState.INTAKE
    documents: List[Dict[str, Any]] = Field(default_factory=list)
    extracted_fields: Dict[str, Any] = Field(default_factory=dict)
    discrepancies: List[Dict[str, Any]] = Field(default_factory=list)
    correction_requests: List[Dict[str, Any]] = Field(default_factory=list)
    form_data: Dict[str, Any] = Field(default_factory=dict)
    audit_log: List[AuditEntry] = Field(default_factory=list)
    retry_count: int = 0
    max_retries: int = 3

    def can_transition_to(self, new_state: PipelineState) -> bool:
        return new_state in VALID_TRANSITIONS.get(self.current_stage, [])

    def transition(self, new_state: PipelineState, message: str = '') -> bool:
        from datetime import datetime
        if not self.can_transition_to(new_state):
            return False
        self.audit_log.append(AuditEntry(
            stage=new_state.value,
            status='transition',
            message=message or f'Transitioned to {new_state.value}',
            timestamp=datetime.utcnow().isoformat(),
        ))
        self.current_stage = new_state
        return True

    def has_open_discrepancies(self) -> bool:
        return any(d.get('status') == 'open' for d in self.discrepancies)

    def exceeded_retries(self) -> bool:
        return self.retry_count >= self.max_retries
