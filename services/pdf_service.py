"""PDF generation services for VeriDocs AI."""
import os
import json
import hashlib
from datetime import datetime

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        HRFlowable, KeepTogether
    )
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


def generate_receipt_pdf(application_id, app):
    """Generate post-submission receipt PDF."""
    from agents.receipt_agent import run
    return run(application_id, app)


def generate_review_pdf(application_id, app):
    """
    Generate a pre-submission application review PDF.
    Shows all extracted fields, verification results, and discrepancies.
    """
    from database.db import get_db_connection

    with get_db_connection(app) as conn:
        app_row = conn.execute("SELECT * FROM applications WHERE id=?",
                               (application_id,)).fetchone()
        docs = conn.execute(
            "SELECT * FROM uploaded_documents WHERE application_id=?",
            (application_id,)
        ).fetchall()
        discs = conn.execute(
            "SELECT * FROM discrepancies WHERE application_id=? ORDER BY created_at",
            (application_id,)
        ).fetchall()
        verif = conn.execute(
            "SELECT * FROM verification_results WHERE application_id=? ORDER BY id DESC",
            (application_id,)
        ).fetchall()

    if not app_row:
        return None

    form_data = json.loads(app_row['form_data'] or '{}')
    service = app_row['service_type'].replace('_', ' ').title()
    app_type = app_row['application_type'].replace('_', ' ').title()

    review_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'reviews')
    os.makedirs(review_dir, exist_ok=True)
    filename = f"review_{application_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.pdf"
    filepath = os.path.join(review_dir, filename)

    if REPORTLAB_AVAILABLE:
        _build_review_pdf(filepath, app_row, form_data, docs, discs, verif,
                          service, app_type, application_id)
    else:
        filepath = filepath.replace('.pdf', '.txt')
        _build_review_txt(filepath, app_row, form_data, docs, discs,
                          service, app_type, application_id)

    return filepath


def _build_review_pdf(filepath, app_row, form_data, docs, discs, verif,
                      service, app_type, application_id):
    """Build the review PDF using ReportLab."""
    doc = SimpleDocTemplate(
        filepath, pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )

    styles = getSampleStyleSheet()

    # Custom styles
    H1 = ParagraphStyle('H1', parent=styles['Title'],
                        fontSize=20, textColor=colors.HexColor('#1e3a5f'),
                        spaceAfter=4, alignment=TA_LEFT)
    H2 = ParagraphStyle('H2', parent=styles['Heading2'],
                        fontSize=13, textColor=colors.HexColor('#1e3a5f'),
                        spaceBefore=14, spaceAfter=5,
                        borderPad=4, leading=16)
    H3 = ParagraphStyle('H3', parent=styles['Heading3'],
                        fontSize=10, textColor=colors.HexColor('#4f46e5'),
                        spaceBefore=8, spaceAfter=3)
    NORMAL = styles['Normal']
    NORMAL.fontSize = 9
    SMALL = ParagraphStyle('SMALL', parent=styles['Normal'],
                           fontSize=8, textColor=colors.HexColor('#64748b'))
    DISCLAIMER = ParagraphStyle('DISC', parent=styles['Normal'],
                                fontSize=7.5, textColor=colors.grey,
                                spaceBefore=10)

    story = []

    # ---- HEADER ----
    story.append(Paragraph('VeriDocs AI', H1))
    story.append(Paragraph(
        f'Application Review Document — {service} ({app_type})',
        ParagraphStyle('sub', parent=styles['Normal'],
                       fontSize=11, textColor=colors.HexColor('#4f46e5'),
                       spaceAfter=4)
    ))
    story.append(HRFlowable(width='100%', thickness=2,
                            color=colors.HexColor('#1e3a5f')))
    story.append(Spacer(1, 0.3*cm))

    # Meta info table
    generated_at = datetime.utcnow().strftime('%d %b %Y, %H:%M UTC')
    meta = [
        ['Application ID', str(application_id),
         'Generated', generated_at],
        ['Service', service,
         'Type', app_type],
        ['Status', app_row['status'].replace('_', ' ').title(),
         'Pipeline Stage', app_row['pipeline_stage']],
    ]
    t = Table(meta, colWidths=[3.5*cm, 6*cm, 3*cm, 5*cm])
    t.setStyle(TableStyle([
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#1e3a5f')),
        ('TEXTCOLOR', (2, 0), (2, -1), colors.HexColor('#1e3a5f')),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1),
         [colors.HexColor('#f0f4ff'), colors.white]),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#c7d2fe')),
        ('PADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.4*cm))

    # ---- SECTION 1: EXTRACTED APPLICATION FIELDS ----
    story.append(Paragraph('1. Auto-Populated Application Fields', H2))
    story.append(Paragraph(
        'Fields extracted by AI agents from your uploaded documents. '
        'Empty fields require manual input before submission.', SMALL))
    story.append(Spacer(1, 0.2*cm))

    FIELD_LABELS = {
        'full_name': 'Full Name', 'given_name': 'Given Name', 'surname': 'Surname',
        'date_of_birth': 'Date of Birth', 'place_of_birth': 'Place of Birth',
        'gender': 'Gender', 'marital_status': 'Marital Status',
        'citizenship': 'Citizenship', 'father_name': "Father's Name",
        'mother_name': "Mother's Name", 'mobile': 'Mobile',
        'email': 'Email', 'present_address': 'Present Address',
        'permanent_address': 'Permanent Address', 'city': 'City',
        'state': 'State', 'pin_code': 'PIN Code', 'country': 'Country',
        'application_category': 'Category', 'passport_type': 'Passport Type',
        'booklet_preference': 'Booklet', 'previous_passport': 'Previous Passport',
    }

    field_rows = [['Field', 'Extracted Value', 'Status']]
    sources = form_data.get('_autofill_sources', {})
    for key, label in FIELD_LABELS.items():
        val = form_data.get(key, '')
        src = sources.get(key, '')
        status = '✓ Extracted' if val else '⚠ Needs Input'
        status_color = colors.HexColor('#059669') if val else colors.HexColor('#d97706')
        display = str(val)[:60] if val else '— Not extracted —'
        field_rows.append([label, display, status])

    ft = Table(field_rows, colWidths=[4*cm, 10*cm, 3.5*cm])
    ft.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a5f')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#c7d2fe')),
        ('PADDING', (0, 0), (-1, -1), 4),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1),
         [colors.white, colors.HexColor('#f8fafc')]),
        ('TEXTCOLOR', (2, 1), (2, -1), colors.HexColor('#059669')),
    ]))
    # Colour empty field status cells
    for i, row in enumerate(field_rows[1:], start=1):
        if '⚠' in row[2]:
            ft.setStyle(TableStyle([
                ('TEXTCOLOR', (2, i), (2, i), colors.HexColor('#d97706')),
                ('BACKGROUND', (0, i), (-1, i), colors.HexColor('#fffbeb')),
            ]))
    story.append(ft)
    story.append(Spacer(1, 0.4*cm))

    # ---- SECTION 2: UPLOADED DOCUMENTS ----
    story.append(Paragraph('2. Uploaded Supporting Documents', H2))
    if docs:
        doc_rows = [['Document Name', 'Category', 'Size', 'Status']]
        for d in docs:
            size_kb = f"{(d['file_size'] or 0) // 1024} KB" if d['file_size'] else '—'
            doc_rows.append([
                str(d['original_filename'])[:40],
                d['document_category'].replace('_', ' ').title(),
                size_kb,
                d['upload_status'].title(),
            ])
        dt = Table(doc_rows, colWidths=[7*cm, 4*cm, 2.5*cm, 4*cm])
        dt.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4f46e5')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8.5),
            ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#c7d2fe')),
            ('PADDING', (0, 0), (-1, -1), 4),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1),
             [colors.white, colors.HexColor('#f8fafc')]),
        ]))
        story.append(dt)
    else:
        story.append(Paragraph('No documents uploaded.', NORMAL))
    story.append(Spacer(1, 0.4*cm))

    # ---- SECTION 3: VERIFICATION RESULTS ----
    total_discs = len(discs)
    resolved = sum(1 for d in discs if d['status'] == 'resolved')
    open_discs = total_discs - resolved

    story.append(Paragraph('3. AI Verification Results', H2))
    summary_data = [
        ['Documents Uploaded', str(len(docs)),
         'Discrepancies Found', str(total_discs)],
        ['Discrepancies Resolved', str(resolved),
         'Remaining Issues', str(open_discs)],
    ]
    st = Table(summary_data, colWidths=[5*cm, 2.5*cm, 5*cm, 2.5*cm])
    st.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#c7d2fe')),
        ('PADDING', (0, 0), (-1, -1), 5),
        ('TEXTCOLOR', (1, 0), (1, -1), colors.HexColor('#4f46e5')),
        ('TEXTCOLOR', (3, 0), (3, 0),
         colors.HexColor('#059669') if resolved == total_discs else colors.HexColor('#d97706')),
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f0f4ff')),
    ]))
    story.append(st)
    story.append(Spacer(1, 0.3*cm))

    if discs:
        story.append(Paragraph('Discrepancy Details', H3))
        disc_rows = [['Field', 'Document 1 Value', 'Document 2 Value', 'Type', 'Status']]
        for d in discs:
            disc_rows.append([
                d['field_name'].replace('_', ' ').title(),
                str(d['doc1_value'] or '')[:30],
                str(d['doc2_value'] or '')[:30],
                d['discrepancy_type'].replace('_', ' '),
                d['status'].upper(),
            ])
        disc_t = Table(disc_rows, colWidths=[3*cm, 4.5*cm, 4.5*cm, 3*cm, 2.5*cm])
        disc_t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#7c3aed')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#c7d2fe')),
            ('PADDING', (0, 0), (-1, -1), 4),
        ]))
        for i, d in enumerate(discs, start=1):
            if d['status'] == 'resolved':
                disc_t.setStyle(TableStyle([
                    ('TEXTCOLOR', (4, i), (4, i), colors.HexColor('#059669')),
                ]))
            else:
                disc_t.setStyle(TableStyle([
                    ('TEXTCOLOR', (4, i), (4, i), colors.HexColor('#dc2626')),
                    ('BACKGROUND', (0, i), (-1, i), colors.HexColor('#fff1f2')),
                ]))
        story.append(disc_t)
    story.append(Spacer(1, 0.4*cm))

    # ---- SECTION 4: AUDIT HASH ----
    story.append(Paragraph('4. Document Integrity Hash', H2))
    payload = json.dumps({
        'application_id': application_id,
        'form_data_keys': sorted(form_data.keys()),
        'doc_count': len(docs),
        'generated_at': generated_at,
    }, sort_keys=True)
    audit_hash = hashlib.sha256(payload.encode()).hexdigest()
    story.append(Paragraph(
        f'<font name="Courier" size="8">{audit_hash}</font>',
        NORMAL
    ))
    story.append(Spacer(1, 0.4*cm))

    # ---- SECTION 5: NEXT STEPS ----
    story.append(Paragraph('5. Next Steps', H2))
    if open_discs > 0:
        next_steps = (
            f'⚠ {open_discs} discrepancy/discrepancies remain unresolved. '
            'Please upload the requested correction documents and re-run verification '
            'before proceeding to submission.'
        )
    else:
        next_steps = (
            '✓ All verifications passed. Review the extracted fields above, '
            'fill in any empty fields, and proceed to the official government portal '
            'to submit your application.'
        )
    story.append(Paragraph(next_steps, NORMAL))
    story.append(Spacer(1, 0.3*cm))

    # Portal reference
    PORTALS = {
        'passport': 'https://www.passportindia.gov.in/',
        'aadhaar': 'https://uidai.gov.in/',
        'pan': 'https://www.incometaxindia.gov.in/en/tax-services/apply-for-pan',
        'voter': 'https://voters.eci.gov.in/',
        'driving_license': 'https://parivahan.gov.in/',
    }
    portal_url = PORTALS.get(app_row['service_type'], '')
    if portal_url:
        story.append(Paragraph(
            f'Official Portal: <a href="{portal_url}" color="#4f46e5">{portal_url}</a>',
            NORMAL
        ))

    # ---- FOOTER DISCLAIMER ----
    story.append(Spacer(1, 0.5*cm))
    story.append(HRFlowable(width='100%', thickness=1, color=colors.grey))
    story.append(Paragraph(
        'DISCLAIMER: This document is generated by VeriDocs AI, an independent '
        'demonstration platform. It is NOT an official government document. '
        'VeriDocs AI is not affiliated with any government department. '
        'All extracted information must be verified before submission to official portals.',
        DISCLAIMER
    ))

    doc.build(story)


def _build_review_txt(filepath, app_row, form_data, docs, discs, service, app_type, application_id):
    """Plain-text fallback when ReportLab is unavailable."""
    lines = [
        'VeriDocs AI — Application Review Document',
        '=' * 60,
        f'Service   : {service}',
        f'Type      : {app_type}',
        f'App ID    : {application_id}',
        f'Status    : {app_row["status"]}',
        f'Generated : {datetime.utcnow().isoformat()}',
        '',
        'EXTRACTED FIELDS',
        '-' * 40,
    ]
    for k, v in form_data.items():
        if not k.startswith('_') and v:
            lines.append(f'{k:30s}: {v}')
    lines += ['', 'DOCUMENTS', '-' * 40]
    for d in docs:
        lines.append(f'{d["original_filename"]} [{d["document_category"]}] {d["upload_status"]}')
    lines += ['', 'DISCREPANCIES', '-' * 40]
    for d in discs:
        lines.append(f'{d["field_name"]}: {d["doc1_value"]} vs {d["doc2_value"]} [{d["status"]}]')
    lines += ['', 'DISCLAIMER: Not an official government document.']
    with open(filepath, 'w') as f:
        f.write('\n'.join(lines))
