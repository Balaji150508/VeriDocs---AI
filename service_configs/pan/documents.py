REQUIRED_DOCUMENTS = {
    'new_pan': [
        {'key': 'identity_proof', 'label': 'Identity Proof', 'required': True,
         'description': 'Aadhaar, Passport, Voter ID, Driving Licence'},
        {'key': 'address_proof', 'label': 'Address Proof', 'required': True,
         'description': 'Aadhaar, Utility Bill, Bank Statement'},
        {'key': 'dob_proof', 'label': 'Date of Birth Proof', 'required': True,
         'description': 'Birth certificate, Aadhaar, Passport'},
    ],
    'name_correction': [
        {'key': 'name_proof', 'label': 'Name Proof', 'required': True,
         'description': 'Gazette notification or affidavit'},
    ],
    'dob_correction': [
        {'key': 'dob_proof', 'label': 'DOB Proof', 'required': True,
         'description': 'Birth certificate or school certificate'},
    ],
    'address_update': [
        {'key': 'address_proof', 'label': 'New Address Proof', 'required': True,
         'description': 'Utility bill or bank statement with new address'},
    ],
}
DOCUMENT_CATEGORIES = {
    'identity_proof': 'Identity Proof',
    'address_proof': 'Address Proof',
    'dob_proof': 'Date of Birth Proof',
    'name_proof': 'Name Proof',
}
