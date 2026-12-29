import os
import re

# Demo extraction data keyed by filename pattern
DEMO_EXTRACTION = {
    'aadhaar': {
        'name': 'Rajesh K. Sharma',
        'dob': '15/08/1988',
        'address': 'Flat 4B, Green Valley Apartments, Koramangala, Bengaluru - 560034',
        'aadhaar_no': 'XXXX-XXXX-1234',
        'doc_type': 'aadhaar',
        '_demo_mode': True,
    },
    'birth_cert': {
        'name': 'Rajesh Kumar Sharma',
        'dob': '15-Aug-1988',
        'place_of_birth': 'New Delhi',
        'father': 'Ramesh Chandra Sharma',
        'mother': 'Sunita Sharma',
        'doc_type': 'birth_certificate',
        '_demo_mode': True,
    },
    'electricity_bill': {
        'name': 'Rajesh K. Sharma',
        'address': 'Flat 4B, Green Valley Apartments, Koramangala, Bengaluru - 560034',
        'bill_date': '01/11/2026',
        'doc_type': 'utility_bill',
        '_demo_mode': True,
    },
    'name_affidavit': {
        'name_old': 'Rajesh K. Sharma',
        'name_new': 'Rajesh Kumar Sharma',
        'name': 'Rajesh Kumar Sharma',
        'sworn_date': '10/12/2026',
        'doc_type': 'affidavit',
        '_demo_mode': True,
    },
    'rental_agreement': {
        'tenant_name': 'Rajesh Kumar Sharma',
        'name': 'Rajesh Kumar Sharma',
        'address': 'Flat 4B, Green Valley Apartments, Koramangala, Bengaluru - 560034',
        'lease_from': '01/03/2024',
        'doc_type': 'rental_agreement',
        '_demo_mode': True,
    },
    'pan_card': {
        'name': 'Rajesh Kumar Sharma',
        'dob': '15/08/1988',
        'pan_number': 'ABCDE1234F',
        'doc_type': 'pan',
        '_demo_mode': True,
    },
    'voter_id': {
        'name': 'Rajesh Kumar Sharma',
        'dob': '15/08/1988',
        'address': 'Flat 4B, Green Valley Apartments, Koramangala, Bengaluru - 560034',
        'voter_id': 'KA/01/234/567890',
        'doc_type': 'voter_id',
        '_demo_mode': True,
    },
    'driving_licence': {
        'name': 'Rajesh Kumar Sharma',
        'dob': '15/08/1988',
        'address': 'Flat 4B, Green Valley Apartments, Koramangala, Bengaluru - 560034',
        'licence_no': 'KA-01-20200012345',
        'doc_type': 'driving_licence',
        '_demo_mode': True,
    },
}

DOC_TYPE_PATTERNS = {
    'aadhaar': 'aadhaar',
    'birth_cert': 'birth_certificate',
    'electricity_bill': 'utility_bill',
    'name_affidavit': 'affidavit',
    'rental_agreement': 'rental_agreement',
    'pan_card': 'pan',
    'voter_id': 'voter_id',
    'driving_licence': 'driving_licence',
    'passport_copy': 'passport',
    'bank_statement': 'bank_statement',
    'school_cert': 'school_certificate',
    'gazette': 'gazette_notification',
}

# Service-specific demo autofill field schemas (used by autofill_agent)
SERVICE_AUTOFILL_FIELDS = {
    'aadhaar': {
        'full_name': ('name', ['aadhaar', 'birth_cert', 'name_affidavit']),
        'date_of_birth': ('dob', ['birth_cert', 'aadhaar']),
        'gender': ('gender', ['aadhaar']),
        'mobile': ('mobile', ['aadhaar']),
        'present_address': ('address', ['aadhaar', 'electricity_bill', 'rental_agreement']),
        'pin_code': ('pin_code', ['aadhaar']),
    },
    'pan': {
        'full_name': ('name', ['birth_cert', 'aadhaar', 'pan_card']),
        'date_of_birth': ('dob', ['birth_cert', 'aadhaar']),
        'father_name': ('father', ['birth_cert']),
        'mobile': ('mobile', ['aadhaar']),
        'email': ('email', ['aadhaar']),
        'present_address': ('address', ['aadhaar', 'electricity_bill']),
    },
    'voter': {
        'full_name': ('name', ['aadhaar', 'birth_cert', 'voter_id']),
        'date_of_birth': ('dob', ['birth_cert', 'aadhaar']),
        'gender': ('gender', ['aadhaar', 'voter_id']),
        'father_name': ('father', ['birth_cert']),
        'present_address': ('address', ['aadhaar', 'electricity_bill', 'voter_id']),
        'state': ('state', ['aadhaar', 'voter_id']),
        'mobile': ('mobile', ['aadhaar']),
    },
    'driving_license': {
        'full_name': ('name', ['aadhaar', 'birth_cert', 'driving_licence']),
        'date_of_birth': ('dob', ['birth_cert', 'aadhaar']),
        'present_address': ('address', ['aadhaar', 'electricity_bill', 'rental_agreement']),
        'pin_code': ('pin_code', ['aadhaar']),
        'mobile': ('mobile', ['aadhaar']),
        'existing_licence_number': ('licence_no', ['driving_licence']),
    },
}


def _match_demo_key(filename):
    fname = os.path.basename(filename).lower()
    for key in DEMO_EXTRACTION:
        if key in fname:
            return key
    return None


def determine_document_type(original_filename, filepath):
    key = _match_demo_key(original_filename)
    if key:
        return DOC_TYPE_PATTERNS.get(key, 'unknown')

    # Try magic bytes
    try:
        with open(filepath, 'rb') as f:
            header = f.read(8)
        if header[:4] == b'%PDF':
            return 'pdf_document'
        if header[:3] == b'\xff\xd8\xff':
            return 'jpeg_image'
        if header[:4] == b'\x89PNG':
            return 'png_image'
    except Exception:
        pass
    return 'unknown'


def extract_text_from_file(filepath):
    """Extract raw text from a file using available methods."""
    ext = os.path.splitext(filepath)[1].lower()

    # Try pymupdf for PDFs
    if ext == '.pdf':
        try:
            import pymupdf
            doc = pymupdf.open(filepath)
            text = ''
            for page in doc:
                text += page.get_text()
            doc.close()
            if text.strip():
                return text
        except Exception:
            pass

    # Try pytesseract for images
    if ext in ('.jpg', '.jpeg', '.png'):
        try:
            import pytesseract
            from PIL import Image
            img = Image.open(filepath)
            text = pytesseract.image_to_string(img)
            if text.strip():
                return text
        except Exception:
            pass

    return ''


def extract_fields_from_file(filepath, original_filename, demo_key=None):
    """Extract structured fields from a document file.

    demo_key: if provided, use pre-configured demo extraction data.
              Only the demo route should pass this — real user uploads never get demo data.
    """
    if demo_key and demo_key in DEMO_EXTRACTION:
        return dict(DEMO_EXTRACTION[demo_key])

    # Try real OCR/text extraction
    text = extract_text_from_file(filepath)
    if text and text.strip():
        return _parse_text_fields(text)

    # Could not extract text — return empty with doc type hint from filename
    doc_type = determine_document_type(original_filename, filepath)
    return {'doc_type': doc_type, '_demo_mode': False}


def _parse_text_fields(text):
    """Parse common fields from raw text using multiple pattern strategies."""
    fields = {}

    # ---- NAME ----
    # Pattern 1: "Name: John Smith" or "Full Name: John Smith"
    m = re.search(r'(?:Full\s*Name|Name)\s*[:\-]\s*([A-Z][a-zA-Z .]+)', text, re.IGNORECASE)
    if m:
        name = m.group(1).strip().rstrip('.')
        if 2 < len(name) < 60:
            fields['name'] = name

    # Pattern 2: ALL CAPS name line (common in Aadhaar/PAN)
    if 'name' not in fields:
        for line in text.split('\n'):
            line = line.strip()
            if re.match(r'^[A-Z][A-Z ]{5,40}$', line) and not any(
                skip in line for skip in ['GOVERNMENT','INDIA','MINISTRY','DEPARTMENT','PASSPORT','AADHAAR']
            ):
                fields['name'] = line.title()
                break

    # ---- DATE OF BIRTH ----
    dob_patterns = [
        r'(?:Date of Birth|DOB|D\.O\.B|Birth Date|Born)\s*[:\-]?\s*(\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{4})',
        r'(?:Date of Birth|DOB|D\.O\.B|Birth Date|Born)\s*[:\-]?\s*(\d{1,2}[-\s][A-Za-z]{3}[-\s]\d{4})',
        r'(?:Date of Birth|DOB|D\.O\.B)\s*[:\-]?\s*(\d{4}[/\-]\d{1,2}[/\-]\d{1,2})',
    ]
    for pat in dob_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            fields['dob'] = m.group(1).strip()
            break

    # ---- GENDER ----
    m = re.search(r'(?:Gender|Sex)\s*[:\-]\s*(Male|Female|Transgender|M|F)', text, re.IGNORECASE)
    if m:
        g = m.group(1).strip().upper()
        fields['gender'] = 'Male' if g in ('MALE','M') else 'Female' if g in ('FEMALE','F') else g

    # ---- ADDRESS ----
    addr_patterns = [
        r'(?:Address|Permanent Address|Present Address|Residence)\s*[:\-]\s*(.+?)(?:\n[A-Z]|\Z)',
        r'(?:Address|Residence)\s*[:\-]\s*(.+)',
    ]
    for pat in addr_patterns:
        m = re.search(pat, text, re.IGNORECASE | re.DOTALL)
        if m:
            addr = ' '.join(m.group(1).split())[:200]
            if len(addr) > 10:
                fields['address'] = addr
                break

    # ---- PIN CODE ----
    m = re.search(r'\b(\d{6})\b', text)
    if m:
        fields['pin_code'] = m.group(1)

    # ---- MOBILE ----
    m = re.search(r'(?:Mobile|Phone|Contact|Mob)\s*[:\-]?\s*(\+?91[-\s]?\d{10}|\d{10})', text, re.IGNORECASE)
    if m:
        fields['mobile'] = m.group(1).strip()

    # ---- FATHER NAME ----
    m = re.search(r"(?:Father'?s?\s*Name|Father)\s*[:\-]\s*([A-Z][a-zA-Z .]+)", text, re.IGNORECASE)
    if m:
        fields['father'] = m.group(1).strip().rstrip('.')

    # ---- MOTHER NAME ----
    m = re.search(r"(?:Mother'?s?\s*Name|Mother)\s*[:\-]\s*([A-Z][a-zA-Z .]+)", text, re.IGNORECASE)
    if m:
        fields['mother'] = m.group(1).strip().rstrip('.')

    # ---- AADHAAR NUMBER (masked) ----
    m = re.search(r'\b(\d{4}\s\d{4}\s\d{4}|\d{12}|XXXX-XXXX-\d{4})\b', text)
    if m:
        fields['aadhaar_no'] = m.group(1)

    # ---- PAN NUMBER ----
    m = re.search(r'\b([A-Z]{5}\d{4}[A-Z])\b', text)
    if m:
        fields['pan_number'] = m.group(1)

    # ---- DOCUMENT TYPE DETECTION ----
    text_lower = text.lower()
    if 'aadhaar' in text_lower or 'uidai' in text_lower:
        fields['doc_type'] = 'aadhaar'
    elif 'income tax' in text_lower or 'permanent account' in text_lower:
        fields['doc_type'] = 'pan'
    elif 'passport' in text_lower:
        fields['doc_type'] = 'passport'
    elif 'voter' in text_lower or 'electoral' in text_lower or 'election commission' in text_lower:
        fields['doc_type'] = 'voter_id'
    elif 'driving licence' in text_lower or 'driving license' in text_lower:
        fields['doc_type'] = 'driving_licence'
    elif 'birth' in text_lower and 'certificate' in text_lower:
        fields['doc_type'] = 'birth_certificate'
    elif 'electricity' in text_lower or 'utility' in text_lower or 'bill' in text_lower:
        fields['doc_type'] = 'utility_bill'
    else:
        fields['doc_type'] = 'document'

    fields['_demo_mode'] = False
    return fields
