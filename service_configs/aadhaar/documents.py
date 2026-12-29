REQUIRED_DOCUMENTS = {
    'new_enrolment': [
        {'key': 'identity_proof', 'label': 'Identity Proof', 'required': True,
         'description': 'Passport, PAN, Voter ID, Driving Licence, etc.'},
        {'key': 'address_proof', 'label': 'Address Proof', 'required': True,
         'description': 'Utility bill, Bank statement, Rent agreement, etc.'},
        {'key': 'dob_proof', 'label': 'Date of Birth Proof', 'required': True,
         'description': 'Birth certificate, Passport, School certificate'},
    ],
    'demographic_update': [
        {'key': 'supporting_proof', 'label': 'Supporting Document', 'required': True,
         'description': 'Document supporting the change requested'},
    ],
    'address_update': [
        {'key': 'address_proof', 'label': 'New Address Proof', 'required': True,
         'description': 'Proof of new address'},
    ],
    'name_correction': [
        {'key': 'name_proof', 'label': 'Name Proof', 'required': True,
         'description': 'Gazette notification, affidavit, or marriage certificate'},
    ],
    'dob_correction': [
        {'key': 'dob_proof', 'label': 'DOB Proof', 'required': True,
         'description': 'Birth certificate or school leaving certificate'},
    ],
}
DOCUMENT_CATEGORIES = {
    'identity_proof': 'Identity Proof',
    'address_proof': 'Address Proof',
    'dob_proof': 'Date of Birth Proof',
    'name_proof': 'Name Proof',
    'supporting_proof': 'Supporting Document',
}
