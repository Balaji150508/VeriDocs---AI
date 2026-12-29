import os
import uuid
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {'pdf', 'jpg', 'jpeg', 'png'}
MAGIC_SIGNATURES = {
    b'\x25\x50\x44\x46': 'pdf',
    b'\xff\xd8\xff': 'jpeg',
    b'\x89\x50\x4e\x47': 'png',
}


def allowed_extension(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def validate_file_content(filepath):
    """Validate file by checking magic bytes."""
    try:
        with open(filepath, 'rb') as f:
            header = f.read(8)
        for magic, ftype in MAGIC_SIGNATURES.items():
            if header[:len(magic)] == magic:
                return True, ftype
        return False, None
    except Exception:
        return False, None


def save_uploaded_file(file, upload_folder, original_filename):
    """Save file securely, return stored_filename."""
    safe_name = secure_filename(original_filename)
    ext = safe_name.rsplit('.', 1)[1].lower() if '.' in safe_name else 'bin'
    stored_filename = f"{uuid.uuid4().hex}.{ext}"
    os.makedirs(upload_folder, exist_ok=True)
    filepath = os.path.join(upload_folder, stored_filename)
    file.save(filepath)
    return stored_filename, filepath


def get_mime_type(filepath):
    try:
        with open(filepath, 'rb') as f:
            header = f.read(8)
        if header[:4] == b'%PDF':
            return 'application/pdf'
        if header[:3] == b'\xff\xd8\xff':
            return 'image/jpeg'
        if header[:4] == b'\x89PNG':
            return 'image/png'
    except Exception:
        pass
    return 'application/octet-stream'
