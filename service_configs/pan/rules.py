NAME_SIMILARITY_THRESHOLD = 0.80
ADDRESS_GAP_DAYS_THRESHOLD = 180

REQUIRED_FIELDS_BY_TYPE = {
    'new_pan': ['full_name', 'date_of_birth', 'father_name', 'mobile', 'email', 'present_address'],
    'name_correction': ['full_name', 'date_of_birth', 'mobile'],
    'dob_correction': ['full_name', 'date_of_birth', 'mobile'],
    'address_update': ['full_name', 'present_address', 'pin_code', 'mobile'],
}
