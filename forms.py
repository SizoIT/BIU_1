"""
WTForms definitions.
"""

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, DateField, TextAreaField, HiddenField, RadioField
from wtforms.validators import DataRequired, Length, Optional

from models import SEMESTERS

class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(min=3, max=80)])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Login")

class StudentForm(FlaskForm):
    student_id = StringField("Student ID", validators=[DataRequired(), Length(max=64)])
    name = StringField("Name", validators=[DataRequired(), Length(max=255)])
    klass = SelectField("Class", choices=[(s, s) for s in SEMESTERS], validators=[DataRequired()])
    submit = SubmitField("Add Student")

class AbsenceForm(FlaskForm):
    # we accept student_id as the identifier typed by the dean
    student_id = StringField("Student ID", validators=[DataRequired()])
    start_date = DateField("Start Date", validators=[DataRequired()], format="%Y-%m-%d")
    end_date = DateField("End Date", validators=[DataRequired()], format="%Y-%m-%d")
    reason = TextAreaField("Reason", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Save Absence")

class ReportFilterForm(FlaskForm):
    report_type = RadioField("Report Type", choices=[("student","Individual Student"), ("class","Class Report")], default="student")
    klass = SelectField("Class", choices=[("", "Select Class")] + [(s,s) for s in SEMESTERS], validators=[Optional()])
    student_id = StringField("Student ID (for individual report)", validators=[Optional()])
    start_date = DateField("Start Date", validators=[Optional()], format="%Y-%m-%d")
    end_date = DateField("End Date", validators=[Optional()], format="%Y-%m-%d")
    submit = SubmitField("Generate Report")
