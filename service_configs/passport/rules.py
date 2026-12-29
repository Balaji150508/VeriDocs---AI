NAME_SIMILARITY_THRESHOLD = 0.75
ADDRESS_GAP_DAYS_THRESHOLD = 180  # days requiring proof

REQUIRED_FIELDS_BY_TYPE = {
    'fresh_passport': [
        'given_name', 'surname', 'date_of_birth', 'place_of_birth', 'gender',
        'father_name', 'mother_name', 'mobile', 'email', 'present_address',
    ],
    'passport_reissue': [
        'given_name', 'surname', 'date_of_birth', 'mobile', 'email',
        'present_address', 'previous_passport_number', 'expiry_date',
    ],
    'change_personal_details': [
        'given_name', 'surname', 'date_of_birth', 'mobile', 'present_address',
    ],
    'address_change': [
        'given_name', 'surname', 'present_address', 'mobile',
    ],
}

DOCUMENT_RULES = {
    'name_mismatch': {
        'description': (
            'Names do not match across documents. Upload an affidavit confirming '
            'both names refer to the same person.'
        ),
        'required_doc': 'name_affidavit',
        'resolution': 'Names reconciled via affidavit',
    },
    'address_mismatch': {
        'description': (
            'Address history shows a gap exceeding the allowed threshold. '
            'Upload a document covering the address gap period.'
        ),
        'required_doc': 'rental_agreement',
        'resolution': 'Address gap covered by rental/residence proof',
    },
    'date_mismatch': {
        'description': 'Date of birth discrepancy detected. Additional proof required.',
        'required_doc': 'additional_dob_proof',
        'resolution': 'DOB confirmed via additional evidence',
    },
}

SIMULATED_ADDRESS_REGISTRY = {
    'applicant_id': 'DEMO-001',
    'historical_address': 'New Delhi',
    'current_address': 'Bengaluru',
    'move_date': '2024-03-01',
    'gap_days': 289,
    'gap_exceeds_threshold': True,
}


def check_name_match(name1, name2):
    from difflib import SequenceMatcher
    if not name1 or not name2:
        return False
    sim = SequenceMatcher(None, name1.lower().strip(), name2.lower().strip()).ratio()
    return sim >= NAME_SIMILARITY_THRESHOLD, sim


def validate_application(form_data, application_type):
    errors = []
    required = REQUIRED_FIELDS_BY_TYPE.get(application_type, [])
    for field in required:
        if not form_data.get(field):
            errors.append(f"Required field missing: {field}")
    return errors
