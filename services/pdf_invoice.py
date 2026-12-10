from io import BytesIO
from datetime import date
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet


def build_invoice_pdf(req_data, settings):
    """Generate a clean, branded PDF invoice for a repair request and return BytesIO."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )
    styles = getSampleStyleSheet()
    elements = []

    company_name = (settings or {}).get('company_name') or 'WeighCare'
    office_address = (settings or {}).get('office_address') or ''
    company_phone = (settings or {}).get('phone') or ''
    company_email = (settings or {}).get('email') or ''

    elements.append(Paragraph(f"<b>{company_name}</b>", styles['Title']))
    contact_line = " | ".join(p for p in [office_address, company_phone, company_email] if p)
    if contact_line:
        elements.append(Paragraph(contact_line, styles['Normal']))
    elements.append(Spacer(1, 8 * mm))

    invoice_no = req_data.get('invoice_number') or f"INV-{req_data['id']:05d}"
    meta_table = Table(
        [
            ["INVOICE", f"Invoice #: {invoice_no}"],
            [f"Request #: {req_data['id']}", f"Date: {date.today().strftime('%Y-%m-%d')}"],
            [f"Status: {req_data.get('status', 'Pending')}", f"Payment: {req_data.get('payment_status', 'Pending')}"],
        ],
        colWidths=[90 * mm, 84 * mm],
    )
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#15803d')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#e2e8f0')),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 6 * mm))

    elements.append(Paragraph("<b>Bill To:</b>", styles['Heading3']))
    elements.append(Paragraph(f"{req_data.get('customer_name', '')}", styles['Normal']))
    if req_data.get('customer_phone'):
        elements.append(Paragraph(f"Phone: {req_data['customer_phone']}", styles['Normal']))
    if req_data.get('customer_address'):
        elements.append(Paragraph(f"Address: {req_data['customer_address']}", styles['Normal']))
    elements.append(Spacer(1, 6 * mm))

    machine_label = req_data.get('machine_name') or req_data.get('machine_type') or 'Weighing Machine'
    if req_data.get('serial_number'):
        machine_label += f" (S/N: {req_data['serial_number']})"

    amount = float(req_data.get('service_amount') or 0.0)
    items_table = Table(
        [
            ["Description", "Machine", "Amount (INR)"],
            [
                Paragraph(req_data.get('problem') or 'Weighing machine service & repair', styles['Normal']),
                Paragraph(machine_label, styles['Normal']),
                f"{amount:,.2f}",
            ],
            ["", "Total", f"{amount:,.2f}"],
        ],
        colWidths=[84 * mm, 55 * mm, 35 * mm],
    )
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTNAME', (1, 2), (-1, 2), 'Helvetica-Bold'),
        ('ALIGN', (2, 0), (2, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#e2e8f0')),
    ]))
    elements.append(items_table)
    elements.append(Spacer(1, 10 * mm))

    elements.append(Paragraph("Thank you for choosing our service.", styles['Italic']))
    doc.build(elements)
    buffer.seek(0)
    return buffer
