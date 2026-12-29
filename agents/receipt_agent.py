import os
import json
import hashlib
from datetime import datetime
from database.db import get_db_connection

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


def run(application_id, app):
    """Generate PDF receipt for submitted application."""
    with get_db_connection(app) as conn:
        app_row = conn.execute("SELECT * FROM applications WHERE id=?", (application_id,)).fetchone()
        sub_row = conn.execute(
            "SELECT * FROM submission_records WHERE application_id=? ORDER BY id DESC LIMIT 1",
            (application_id,)
        ).fetchone()
        discs = conn.execute(
            "SELECT * FROM discrepancies WHERE application_id=?",
            (application_id,)
        ).fetchall()

    if not app_row or not sub_row:
        return {'status': 'error', 'message': 'No submission record found'}

    form_data = json.loads(app_row['form_data'] or '{}')
    gateway_response = json.loads(sub_row['gateway_response'] or '{}')
    ref_num = sub_row['reference_number']
    applicant_name = form_data.get('full_name', 'Demo Applicant')

    receipt_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'receipts')
    os.makedirs(receipt_dir, exist_ok=True)
    filename = f"receipt_{ref_num.replace('-', '_')}.pdf"
    filepath = os.path.join(receipt_dir, filename)

    if REPORTLAB_AVAILABLE:
        _generate_pdf(filepath, app_row, sub_row, form_data, gateway_response, discs)
    else:
        _generate_text_receipt(filepath.replace('.pdf', '.txt'), app_row, sub_row, form_data, gateway_response, discs)
        filepath = filepath.replace('.pdf', '.txt')

    with get_db_connection(app) as conn:
        conn.execute(
            """INSERT INTO agent_execution_logs (application_id, agent_name, stage, status, log_data, completed_at)
               VALUES (?,?,?,?,?,?)""",
            (application_id, 'ReceiptAgent', 'RECEIPT', 'completed',
             json.dumps({'receipt_file': filename, 'reference_number': ref_num}),
             datetime.utcnow().isoformat())
        )
        conn.execute(
            "UPDATE applications SET status='completed', pipeline_stage='COMPLETED', updated_at=? WHERE id=?",
            (datetime.utcnow().isoformat(), application_id)
        )

    return {'status': 'completed', 'receipt_file': filename, 'filepath': filepath, 'reference_number': ref_num}


def _generate_pdf(filepath, app_row, sub_row, form_data, gateway_response, discs):
    doc = SimpleDocTemplate(filepath, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    story = []

    title_style = ParagraphStyle('Title', parent=styles['Title'],
                                 fontSize=20, textColor=colors.HexColor('#1e3a8a'),
                                 spaceAfter=4)
    subtitle_style = ParagraphStyle('Sub', parent=styles['Normal'],
                                    fontSize=10, textColor=colors.HexColor('#6366f1'),
                                    spaceAfter=12, alignment=TA_CENTER)
    heading_style = ParagraphStyle('Heading', parent=styles['Heading2'],
                                   fontSize=12, textColor=colors.HexColor('#1e3a8a'),
                                   spaceBefore=12, spaceAfter=6)
    normal_style = styles['Normal']
    disclaimer_style = ParagraphStyle('Disclaimer', parent=styles['Normal'],
                                      fontSize=8, textColor=colors.grey,
                                      spaceBefore=12)

    story.append(Paragraph('VeriDocs AI', title_style))
    story.append(Paragraph('Application Verification Receipt', subtitle_style))
    story.append(HRFlowable(width='100%', thickness=2, color=colors.HexColor('#1e3a8a')))
    story.append(Spacer(1, 0.4*cm))

    ref_num = sub_row['reference_number']
    submitted_at = sub_row['submitted_at']
    service_type = app_row['service_type'].replace('_', ' ').title()

    info_data = [
        ['Reference Number:', ref_num],
        ['Service:', service_type],
        ['Applicant:', form_data.get('full_name', 'Demo Applicant')],
        ['Application Type:', app_row['application_type'].replace('_', ' ').title()],
        ['Submitted At:', submitted_at],
        ['Status:', 'DEMO SUBMITTED (Simulated)'],
    ]
    t = Table(info_data, colWidths=[5*cm, 12*cm])
    t.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#1e3a8a')),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.HexColor('#f0f4ff'), colors.white]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#c7d2fe')),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.5*cm))

    story.append(Paragraph('Verification Summary', heading_style))
    total = len(discs)
    resolved = sum(1 for d in discs if d['status'] == 'resolved')
    story.append(Paragraph(f'Total discrepancies detected: {total}', normal_style))
    story.append(Paragraph(f'Discrepancies resolved: {resolved}', normal_style))
    story.append(Spacer(1, 0.3*cm))

    if discs:
        disc_data = [['Field', 'Type', 'Status']]
        for d in discs:
            disc_data.append([d['field_name'], d['discrepancy_type'], d['status'].upper()])
        dt = Table(disc_data, colWidths=[5*cm, 7*cm, 5*cm])
        dt.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a8a')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#c7d2fe')),
            ('PADDING', (0, 0), (-1, -1), 5),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f4ff')]),
        ]))
        story.append(dt)
        story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph('Audit Hash (SHA-256)', heading_style))
    audit_hash = gateway_response.get('audit_hash', 'N/A')
    story.append(Paragraph(f'<font name="Courier" size="8">{audit_hash}</font>', normal_style))

    story.append(Spacer(1, 0.5*cm))
    story.append(HRFlowable(width='100%', thickness=1, color=colors.grey))
    story.append(Paragraph(
        'DISCLAIMER: This receipt is generated by VeriDocs AI, an independent demonstration platform. '
        'The reference number above is a simulated identifier and is NOT an official government application '
        'reference number. VeriDocs AI is not affiliated with any government department. For official '
        'applications, use the respective government portals directly.',
        disclaimer_style
    ))

    doc.build(story)


def _generate_text_receipt(filepath, app_row, sub_row, form_data, gateway_response, discs):
    lines = [
        'VeriDocs AI — Application Verification Receipt',
        '=' * 60,
        f"Reference Number : {sub_row['reference_number']}",
        f"Service          : {app_row['service_type'].replace('_', ' ').title()}",
        f"Applicant        : {form_data.get('full_name', 'Demo Applicant')}",
        f"Submitted At     : {sub_row['submitted_at']}",
        f"Status           : DEMO SUBMITTED (Simulated)",
        '',
        'Verification Summary',
        '-' * 40,
        f"Total discrepancies: {len(discs)}",
        f"Resolved: {sum(1 for d in discs if d['status'] == 'resolved')}",
        '',
        f"Audit Hash: {gateway_response.get('audit_hash', 'N/A')}",
        '',
        'DISCLAIMER: This is a demonstration receipt only. Not an official government document.',
    ]
    with open(filepath, 'w') as f:
        f.write('\n'.join(lines))
