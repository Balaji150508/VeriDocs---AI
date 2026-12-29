NAME_SIMILARITY_THRESHOLD = 0.80
ADDRESS_GAP_DAYS_THRESHOLD = 180

REQUIRED_FIELDS_BY_TYPE = {
    'demographic_update': ['full_name', 'date_of_birth', 'mobile', 'present_address'],
    'address_update': ['full_name', 'mobile', 'present_address', 'pin_code'],
    'name_correction': ['full_name', 'date_of_birth', 'mobile'],
    'dob_correction': ['full_name', 'date_of_birth', 'mobile'],
    'new_enrolment': ['full_name', 'date_of_birth', 'gender', 'mobile', 'present_address'],
}
