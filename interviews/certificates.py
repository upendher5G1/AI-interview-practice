import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


def _draw_border(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#1a3c6e"))
    canvas.setLineWidth(3)
    margin = 0.35 * inch
    canvas.rect(margin, margin, doc.pagesize[0] - 2 * margin, doc.pagesize[1] - 2 * margin)
    canvas.setLineWidth(0.75)
    inner_margin = 0.45 * inch
    canvas.rect(
        inner_margin, inner_margin,
        doc.pagesize[0] - 2 * inner_margin, doc.pagesize[1] - 2 * inner_margin,
    )
    canvas.restoreState()


def generate_certificate_pdf(certificate):
    """
    Builds a completion certificate PDF for the given Certificate instance
    and returns the raw PDF bytes. Uses reportlab Platypus so the layout
    is simple to maintain and doesn't depend on absolute coordinates.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(letter),
        leftMargin=1 * inch,
        rightMargin=1 * inch,
        topMargin=1.4 * inch,
        bottomMargin=1 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CertTitle", parent=styles["Title"], fontSize=30, spaceAfter=6,
        textColor=colors.HexColor("#1a3c6e"),
    )
    subtitle_style = ParagraphStyle(
        "CertSubtitle", parent=styles["Normal"], fontSize=13, alignment=1,
        textColor=colors.HexColor("#555555"), spaceAfter=18,
    )
    name_style = ParagraphStyle(
        "CertName", parent=styles["Title"], fontSize=26, alignment=1,
        textColor=colors.HexColor("#111111"), spaceAfter=10,
    )
    body_style = ParagraphStyle(
        "CertBody", parent=styles["Normal"], fontSize=13, alignment=1,
        textColor=colors.HexColor("#333333"), spaceAfter=6, leading=18,
    )
    footer_style = ParagraphStyle(
        "CertFooter", parent=styles["Normal"], fontSize=9, alignment=1,
        textColor=colors.HexColor("#888888"),
    )

    story = []
    story.append(Spacer(1, 60))
    story.append(Paragraph("Certificate of Completion", title_style))
    story.append(Paragraph("AI Interview Preparation &amp; Resume Review Platform", subtitle_style))
    story.append(Spacer(1, 20))
    story.append(Paragraph("This certifies that", body_style))
    story.append(Paragraph(certificate.candidate_name, name_style))
    story.append(Paragraph(
        f"has successfully completed a mock interview for the role of "
        f"<b>{certificate.get_job_role_display()}</b> "
        f"({certificate.get_interview_type_display()} track)",
        body_style,
    ))
    story.append(Paragraph(
        f"with an overall score of <b>{certificate.overall_score:.1f} / 10</b>",
        body_style,
    ))
    story.append(Spacer(1, 26))

    details_table = Table(
        [
            ["Issued On", certificate.issued_at.strftime("%B %d, %Y")],
            ["Verification ID", str(certificate.verification_id)],
        ],
        colWidths=[1.8 * inch, 4 * inch],
    )
    details_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#555555")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(details_table)
    story.append(Spacer(1, 30))
    story.append(Paragraph(
        "Verify this certificate's authenticity at "
        f"/certificates/verify/{certificate.verification_id}/",
        footer_style,
    ))

    doc.build(story, onFirstPage=_draw_border, onLaterPages=_draw_border)
    return buffer.getvalue()
