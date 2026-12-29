NAME_SIMILARITY_THRESHOLD = 0.80
ADDRESS_GAP_DAYS_THRESHOLD = 180

REQUIRED_FIELDS_BY_TYPE = {
    'learners_licence': ['full_name', 'date_of_birth', 'mobile', 'present_address', 'licence_category'],
    'new_driving_licence': ['full_name', 'date_of_birth', 'mobile', 'present_address', 'licence_category'],
    'renewal': ['full_name', 'date_of_birth', 'mobile', 'existing_licence_number', 'licence_expiry'],
    'address_change': ['full_name', 'present_address', 'pin_code', 'mobile', 'existing_licence_number'],
    'details_correction': ['full_name', 'date_of_birth', 'mobile', 'existing_licence_number'],
}
