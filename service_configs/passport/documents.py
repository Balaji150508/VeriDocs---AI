REQUIRED_DOCUMENTS = {
    'fresh_passport': [
        {
            'key': 'identity_proof',
            'label': 'Identity Proof',
            'description': 'Aadhaar Card, Voter ID, PAN Card, or Driving Licence',
            'required': True,
        },
        {
            'key': 'address_proof',
            'label': 'Address Proof',
            'description': 'Aadhaar Card, Utility Bill (not older than 1 year), Bank Statement',
            'required': True,
        },
        {
            'key': 'dob_proof',
            'label': 'Date of Birth Proof',
            'description': 'Birth Certificate, School Leaving Certificate, or Aadhaar Card',
            'required': True,
        },
    ],
    'passport_reissue': [
        {
            'key': 'old_passport',
            'label': 'Existing Passport (copy)',
            'description': 'First and last page of existing passport',
            'required': True,
        },
        {
            'key': 'address_proof',
            'label': 'Address Proof',
            'description': 'Current address proof',
            'required': True,
        },
    ],
    'address_change': [
        {
            'key': 'new_address_proof',
            'label': 'New Address Proof',
            'description': 'Proof of new address (utility bill, rental agreement, etc.)',
            'required': True,
        },
        {
            'key': 'old_passport',
            'label': 'Existing Passport',
            'description': 'First and last page of existing passport',
            'required': True,
        },
    ],
    'change_personal_details': [
        {
            'key': 'supporting_proof',
            'label': 'Supporting Document',
            'description': 'Gazette notification, affidavit, or court order as applicable',
            'required': True,
        },
        {
            'key': 'old_passport',
            'label': 'Existing Passport',
            'description': 'First and last page of existing passport',
            'required': True,
        },
    ],
}

DOCUMENT_CATEGORIES = {
    'identity_proof': 'Identity Proof',
    'address_proof': 'Address Proof',
    'dob_proof': 'Date of Birth Proof',
    'old_passport': 'Existing Passport',
    'new_address_proof': 'New Address Proof',
    'supporting_proof': 'Supporting Document',
    'name_affidavit': 'Name Affidavit',
    'rental_agreement': 'Rental / Residence Agreement',
    'additional_dob_proof': 'Additional DOB Proof',
}
