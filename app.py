"""
Main Flask application. Routes, auth, and wiring.
"""

import os
from datetime import date, datetime, timedelta
from io import BytesIO

from flask import (Flask, render_template, redirect, url_for, flash,
                   request, send_file, jsonify)
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash, generate_password_hash

from models import db, Student, Absence, User, SEMESTERS
from forms import LoginForm, StudentForm, AbsenceForm, ReportFilterForm
from pdf_utils import generate_student_pdf, generate_class_pdf
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def create_app(db_path="sqlite:///{}".format(os.path.join(BASE_DIR, "app.db"))):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", db_path)
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = "login"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # -- Routes --
    @app.route("/")
    @login_required
    def index():
        # Dashboard metrics
        counts = {sem: Student.query.filter_by(klass=sem).count() for sem in SEMESTERS}
        # this week's absences summary
        today = date.today()
        start_week = today - timedelta(days=today.weekday())
        end_week = start_week + timedelta(days=6)
        week_count = Absence.query.filter(Absence.start_date <= end_week, Absence.end_date >= start_week).count()
        recent_absences = Absence.query.order_by(Absence.created_at.desc()).limit(8).all()
        return render_template("index.html", counts=counts, week_count=week_count, recent_absences=recent_absences)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for("index"))
        form = LoginForm()
        if form.validate_on_submit():
            user = User.query.filter_by(username=form.username.data).first()
            if user and check_password_hash(user.password_hash, form.password.data):
                login_user(user)
                flash("Logged in successfully.", "success")
                return redirect(url_for("index"))
            flash("Invalid credentials.", "danger")
        return render_template("login.html", form=form)

    @app.route("/logout")
    @login_required
    def logout():
        logout_user()
        flash("Logged out.", "info")
        return redirect(url_for("login"))

    # Manage students
    @app.route("/students", methods=["GET", "POST"])
    @login_required
    def manage_students():
        form = StudentForm()
        if form.validate_on_submit():
            # create student
            s = Student(student_id=form.student_id.data.strip(),
                        name=form.name.data.strip(),
                        klass=form.klass.data)
            db.session.add(s)
            db.session.commit()
            flash("Student added.", "success")
            return redirect(url_for("manage_students"))
        students = Student.query.order_by(Student.klass, Student.name).all()
        return render_template("manage_students.html", form=form, students=students, semesters=SEMESTERS)

    @app.route("/students/delete/<int:student_pk>", methods=["POST"])
    @login_required
    def delete_student(student_pk):
        s = Student.query.get_or_404(student_pk)
        db.session.delete(s)
        db.session.commit()
        flash("Student deleted.", "warning")
        return redirect(url_for("manage_students"))

    # Add absence
    @app.route("/absences/add", methods=["GET", "POST"])
    @login_required
    def add_absence():
        form = AbsenceForm()
        if form.validate_on_submit():
            # find student by id
            student = Student.query.filter_by(student_id=form.student_id.data.strip()).first()
            if not student:
                flash("Student not found. Please check Student ID.", "danger")
            else:
                a = Absence(student_id=student.id,
                            start_date=form.start_date.data,
                            end_date=form.end_date.data,
                            reason=form.reason.data.strip(),
                            entered_by=current_user.id)
                db.session.add(a)
                db.session.commit()
                flash("Absence recorded.", "success")
                return redirect(url_for("view_absences", student_pk=student.id))
        return render_template("add_absence.html", form=form, semesters=SEMESTERS)

    @app.route("/absences/student/<int:student_pk>")
    @login_required
    def view_absences(student_pk):
        student = Student.query.get_or_404(student_pk)
        absences = Absence.query.filter_by(student_id=student.id).order_by(Absence.start_date.desc()).all()
        return render_template("view_absences.html", student=student, absences=absences)

    @app.route("/absences/edit/<int:absence_pk>", methods=["GET","POST"])
    @login_required
    def edit_absence(absence_pk):
        a = Absence.query.get_or_404(absence_pk)
        form = AbsenceForm()
        # Provide student_id field value from Student record (student.student_id)
        if request.method == "GET":
            form.student_id.data = a.student.student_id
            form.start_date.data = a.start_date
            form.end_date.data = a.end_date
            form.reason.data = a.reason
        if form.validate_on_submit():
            a.start_date = form.start_date.data
            a.end_date = form.end_date.data
            a.reason = form.reason.data.strip()
            db.session.commit()
            flash("Absence updated.", "success")
            return redirect(url_for("view_absences", student_pk=a.student.id))
        return render_template("add_absence.html", form=form, edit=True, semesters=SEMESTERS)

    @app.route("/absences/delete/<int:absence_pk>", methods=["POST"])
    @login_required
    def delete_absence(absence_pk):
        a = Absence.query.get_or_404(absence_pk)
        student_pk = a.student.id
        db.session.delete(a)
        db.session.commit()
        flash("Absence deleted.", "warning")
        return redirect(url_for("view_absences", student_pk=student_pk))

    # Reports
    @app.route("/reports", methods=["GET", "POST"])
    @login_required
    def reports():
        form = ReportFilterForm()
        if form.validate_on_submit():
            # either individual student or class report
            if form.report_type.data == "student":
                student = Student.query.filter_by(student_id=form.student_id.data.strip()).first()
                if not student:
                    flash("Student not found.", "danger")
                    return redirect(url_for("reports"))
                # generate PDF and return
                pdf_bytes = generate_student_pdf(student, form.start_date.data, form.end_date.data)
                return send_file(BytesIO(pdf_bytes), mimetype="application/pdf",
                                 as_attachment=True,
                                 download_name=f"{student.student_id}_absence_report.pdf")
            else:
                # class report
                klass = form.klass.data
                pdf_bytes = generate_class_pdf(klass, form.start_date.data, form.end_date.data)
                return send_file(BytesIO(pdf_bytes), mimetype="application/pdf",
                                 as_attachment=True,
                                 download_name=f"{klass}_absence_report.pdf")
        return render_template("reports.html", form=form, semesters=SEMESTERS)

    # Autocomplete search API for student names / ids
    @app.route("/api/search_students")
    @login_required
    def api_search_students():
        q = request.args.get("q", "").strip()
        klass = request.args.get("klass")
        query = Student.query
        if klass:
            query = query.filter_by(klass=klass)
        if q:
            like = f"%{q}%"
            query = query.filter((Student.student_id.ilike(like)) | (Student.name.ilike(like)))
        results = query.order_by(Student.name).limit(10).all()
        return jsonify([{"id": s.id, "student_id": s.student_id, "name": s.name, "klass": s.klass} for s in results])

    # Export Excel of absences
    @app.route("/export/excel")
    @login_required
    def export_excel():
        start = request.args.get("start")
        end = request.args.get("end")
        klass = request.args.get("klass")
        q = Absence.query.join(Student)
        if start:
            q = q.filter(Absence.start_date >= datetime.fromisoformat(start).date())
        if end:
            q = q.filter(Absence.end_date <= datetime.fromisoformat(end).date())
        if klass:
            q = q.filter(Student.klass == klass)
        rows = []
        for a in q.order_by(Absence.start_date.desc()).all():
            rows.append({
                "StudentID": a.student.student_id,
                "StudentName": a.student.name,
                "Class": a.student.klass,
                "StartDate": a.start_date.isoformat(),
                "EndDate": a.end_date.isoformat(),
                "Days": (a.end_date - a.start_date).days + 1,
                "Reason": a.reason
            })
        df = pd.DataFrame(rows)
        buf = BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Absences")
        buf.seek(0)
        return send_file(buf, as_attachment=True, download_name="absences.xlsx", mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
