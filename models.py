"""
DB models using Flask-SQLAlchemy.
"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()

# Permanent classes
SEMESTERS = ["Semester2 - ICT Afternoon", "Semester2 - CS Evening", "Semester6 - ICT Afternoon"]

class Student(db.Model):
    __tablename__ = "students"
    id = db.Column(db.Integer, primary_key=True)
    # unique human ID used for lookup (ex: matric number)
    student_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    name = db.Column(db.String(255), nullable=False, index=True)
    klass = db.Column(db.String(20), nullable=False, index=True)

    absences = db.relationship("Absence", back_populates="student", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Student {self.student_id} - {self.name}>"

class Absence(db.Model):
    __tablename__ = "absences"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    start_date = db.Column(db.Date, nullable=False, index=True)
    end_date = db.Column(db.Date, nullable=False, index=True)
    reason = db.Column(db.Text, nullable=True)
    entered_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)

    student = db.relationship("Student", back_populates="absences")
    entered_user = db.relationship("User")

    def __repr__(self):
        return f"<Absence {self.student_id}: {self.start_date} to {self.end_date}>"

class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, index=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(255), nullable=True)

    def __repr__(self):
        return f"<User {self.username}>"
