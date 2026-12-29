NAME_SIMILARITY_THRESHOLD = 0.80
ADDRESS_GAP_DAYS_THRESHOLD = 180

REQUIRED_FIELDS_BY_TYPE = {
    'new_registration': ['full_name', 'date_of_birth', 'gender', 'present_address', 'state', 'mobile'],
    'correction': ['full_name', 'date_of_birth', 'mobile'],
    'address_shifting': ['full_name', 'present_address', 'state', 'mobile'],
    'replacement': ['full_name', 'date_of_birth', 'mobile'],
}
