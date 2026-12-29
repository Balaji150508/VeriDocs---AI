import re
from datetime import datetime


def validate_email(email):
    return bool(re.match(r'^[^@]+@[^@]+\.[^@]+$', email or ''))


def validate_mobile(mobile):
    cleaned = re.sub(r'[\s\-\+]', '', mobile or '')
    return len(cleaned) >= 10 and cleaned.lstrip('+').isdigit()


def validate_pin_code(pin):
    return bool(re.match(r'^\d{6}$', pin or ''))


def validate_date_format(date_str):
    formats = ['%d/%m/%Y', '%d-%m-%Y', '%Y-%m-%d', '%d-%b-%Y']
    for fmt in formats:
        try:
            datetime.strptime(date_str.strip(), fmt)
            return True
        except (ValueError, AttributeError):
            continue
    return False


def validate_name(name):
    if not name or len(name.strip()) < 2:
        return False, 'Name is required'
    if re.search(r'\d', name):
        return False, 'Name cannot contain digits'
    return True, None
