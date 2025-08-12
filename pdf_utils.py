"""
PDF generation utilities using ReportLab.
Generates:
 - Student PDF report
 - Class PDF report
"""

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from io import BytesIO
from datetime import date

from models import db, Student, Absence

# Path to the logo file
DEFAULT_LOGO_PATH = "static/images/Logo.jpg"

def _logo_and_header(story, styles, logo_path=None, title="Absence Report"):
    # Use provided logo_path or default
    logo_path = logo_path or DEFAULT_LOGO_PATH
    if logo_path:
        try:
            img = Image(logo_path, width=80, height=80)
            story.append(img)
        except Exception:
            pass
    story.append(Paragraph("<b>Beder International University</b>", styles["Title"]))
    story.append(Paragraph(title, styles["Heading2"]))
    story.append(Spacer(1, 10))

def generate_student_pdf(student, start=None, end=None, logo_path=None):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    _logo_and_header(story, styles, logo_path, title=f"Absence Report - {student.name}")

    # filter absences by dates if provided
    q = Absence.query.filter_by(student_id=student.id)
    if start:
        q = q.filter(Absence.start_date >= start)
    if end:
        q = q.filter(Absence.end_date <= end)
    absences = q.order_by(Absence.start_date).all()

    data = [["Start Date", "End Date", "Days", "Reason"]]
    for a in absences:
        days = (a.end_date - a.start_date).days + 1
        data.append([a.start_date.isoformat(), a.end_date.isoformat(), str(days), a.reason or ""])

    if len(data) == 1:
        story.append(Paragraph("No absence records found for the selected range.", styles["Normal"]))
    else:
        t = Table(data, colWidths=[80,80,40,300])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#f2f2f2")),
            ("GRID", (0,0), (-1,-1), 0.5, colors.grey),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
        ]))
        story.append(t)

    story.append(Spacer(1, 30))
    # signature block
    story.append(Paragraph("______________________________", styles["Normal"]))
    story.append(Paragraph("Dean / Authorized Signatory", styles["Normal"]))
    doc.build(story)
    pdf = buffer.getvalue()
    buffer.close()
    return pdf

def generate_class_pdf(klass, start=None, end=None, logo_path=None):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    _logo_and_header(story, styles, logo_path, title=f"{klass} - Absence Report")

    # get students in class and their absences
    students = Student.query.filter_by(klass=klass).order_by(Student.name).all()
    data = [["Student ID", "Name", "Start Date", "End Date", "Days", "Reason"]]
    for s in students:
        q = Absence.query.filter_by(student_id=s.id)
        if start:
            q = q.filter(Absence.start_date >= start)
        if end:
            q = q.filter(Absence.end_date <= end)
        for a in q.order_by(Absence.start_date):
            days = (a.end_date - a.start_date).days + 1
            data.append([s.student_id, s.name, a.start_date.isoformat(), a.end_date.isoformat(), str(days), a.reason or ""])

    if len(data) == 1:
        story.append(Paragraph("No absences found for this class in the selected range.", styles["Normal"]))
    else:
        t = Table(data, colWidths=[70,120,70,70,40,150])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#f2f2f2")),
            ("GRID", (0,0), (-1,-1), 0.4, colors.grey),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
        ]))
        story.append(t)

    story.append(Spacer(1, 30))
    story.append(Paragraph("______________________________", styles["Normal"]))
    story.append(Paragraph("Dean / Authorized Signatory", styles["Normal"]))
    doc.build(story)
    pdf = buffer.getvalue()
    buffer.close()
    return pdf
