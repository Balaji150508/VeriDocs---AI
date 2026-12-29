REQUIRED_DOCUMENTS = {
    'new_registration': [
        {'key': 'identity_proof', 'label': 'Identity Proof', 'required': True,
         'description': 'Aadhaar, PAN, Passport, Driving Licence'},
        {'key': 'address_proof', 'label': 'Address Proof', 'required': True,
         'description': 'Aadhaar, Utility bill, Bank passbook'},
        {'key': 'dob_proof', 'label': 'Age Proof', 'required': True,
         'description': 'Birth certificate, School certificate, Aadhaar'},
    ],
    'correction': [
        {'key': 'supporting_proof', 'label': 'Supporting Proof', 'required': True,
         'description': 'Document showing the correct information'},
    ],
    'address_shifting': [
        {'key': 'address_proof', 'label': 'New Address Proof', 'required': True,
         'description': 'Proof of new address'},
    ],
    'replacement': [
        {'key': 'identity_proof', 'label': 'Identity Proof', 'required': True,
         'description': 'Any valid identity document'},
    ],
}
DOCUMENT_CATEGORIES = {
    'identity_proof': 'Identity Proof',
    'address_proof': 'Address Proof',
    'dob_proof': 'Age Proof',
    'supporting_proof': 'Supporting Document',
}
