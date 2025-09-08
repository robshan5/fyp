import csv
import os
from io import StringIO

from flask import (Blueprint, Response, flash, redirect, render_template,
                   request, send_file, url_for)
from flask_login import current_user, login_required
from sqlalchemy import exists, func, select
from werkzeug.utils import secure_filename

from . import db
from .models import Admin, Request, Student, Supervisor

views = Blueprint("views", __name__)

UPLOAD_PATH = 'applications/'
STUDENT_CSV_PATH = 'website/static/'


#students page
@views.route("/student", methods=["GET", "POST"])
@login_required
def student_portal():
    if not isinstance(current_user, Student):
        return "No Access", 403

    #requesting supervisors
    if request.method == "POST":
        requests = request.form.getlist("lecturer_id")
        if requests:
            for supervisor in requests:
                #has the student already requested this supervisor
                if Request.query.filter_by(
                    student_id=current_user.id, supervisor_id=supervisor
                ).first():
                    flash("Request already sent", category="error")
                else:
                    #check request count
                    request_ct = db.session.query(Request).filter_by(student_id=current_user.id, status='pending').count()
                    if request_ct == 5:
                        flash("Maximun Requests Reached", category='error')
                    #creating new request
                    new_request = Request()
                    new_request.supervisor_id = supervisor
                    new_request.student_id = current_user.id
                    db.session.add(new_request)
                    db.session.commit()
            return redirect(url_for("views.student_portal"))

    lecturers = Supervisor.query.all()

    lec_list = []
    for lecturer in lecturers:
        request_count = Request.query.filter_by(
            supervisor_id=lecturer.id, status="pending"
        ).count()
        accept_count = Request.query.filter_by(
            supervisor_id=lecturer.id, status='accepted'
        ).count()
        lec_list.append((lecturer, request_count, accept_count))

    requests = Request.query.filter_by(student_id=current_user.id).all()

    # needs to be a dictionary to show status and name
    req_list = []
    for application in requests:
        supervisor_id = application.supervisor_id
        supervisor = Supervisor.query.filter_by(id=supervisor_id).first()
        status = application.status
        req_list.append((supervisor, status))

    request_count = db.session.query(Request).filter_by(student_id=current_user.id, status='pending').count()

    return render_template(
        "student_portal.html", lecturers=lec_list, user=current_user, requests=req_list, request_count=5-request_count
    )


#supervisor page
@views.route("/supervisor", methods=["GET", "POST"])
@login_required
def supervisor_portal():
    if not isinstance(current_user, Supervisor):
        return "No Access", 403

    #updating profile
    if request.method == "POST":
        about = request.form.get("research")
        numAccepting = request.form.get("numAccepting")
        current_user.numAccepting = numAccepting
        current_user.about = about

        db.session.commit()
        return redirect(url_for("views.supervisor_portal"))

    # getting all instances of a request for this supervisor
    requests = Request.query.filter_by(supervisor_id=current_user.id).all()

    # instances of each student in the requests
    students = [(req.student_id, req.status) for req in requests]
    sdt_list = []
    for student in students:
        sdt_list.append((Student.query.filter_by(id=student[0]).first(), student[1]))

    admin = Admin.query.filter_by(id=1).first()
    accept_count = db.session.query(Request).filter_by(supervisor_id=current_user.id, status='accepted').count()
    #the min the supervisor can have from their accepted count
    lower_lim = accept_count
    if admin:
        if admin.minStudents > accept_count:
            lower_lim = admin.minStudents        
       
    return render_template(
        "supervisor_portal.html", user=current_user, students=sdt_list, admin=admin, accept_count=accept_count, lower_lim=lower_lim
    )


#admin page
@views.route('/admin', methods=['GET', 'POST'])
@login_required
def admin_portal():
    if not isinstance(current_user, Admin):
        return "No Access", 403

    accepted = func.count(Request.id).filter(Request.status == "accepted")
    rejected = func.count(Request.id).filter(Request.status == "rejected")
    pending = func.count(Request.id).filter(Request.status == "pending")

    # for supervisor graph
    supervisors_data = (
        db.session.query(
            Supervisor,
            func.count(Request.id).label("total_requests"),
            accepted.label("accepted_count"),
            rejected.label("rejected_count"),
            pending.label('pending_count')
        )
        .outerjoin(Request, Request.supervisor_id == Supervisor.id)
        .group_by(Supervisor.id)
    ).all()

    # list of accepted students for each supervisor
    accepted_students = []
    supervisors = Supervisor.query.all()

    for supervisor in supervisors:
        accepted_requests = Request.query.filter_by(status='accepted', supervisor_id=supervisor.id)

        students = []
        for request in accepted_requests:
            student = Student.query.filter_by(id=request.student_id).first()
            if student:
                students.append(student)

        accepted_students.append((supervisor, students))

    #for student table
    students_data = []
    students = Student.query.all()

    for student in students:
        status = (db.session.query(
            func.count(Request.id).label("total"),
            rejected.label('rejected'),
            pending.label('pending'),
        )).filter(Request.student_id == student.id).one()

        supervisors = (db.session.query(
            Supervisor,
            Request.status
        ).outerjoin(Request, Request.supervisor_id == Supervisor.id)
        .filter(Request.student_id == student.id).all())

        students_data.append((student, status.total, status.rejected, status.pending, supervisors))


    #students without supervisors
    subq = (
        select(Request.id)
        .where(
            Request.student_id == Student.id,
            Request.status == "accepted"
        )
    )

    students_no_supervisor = (
        db.session.query(Student)
        .filter(~exists(subq))
    ).all()
    # Students who haven't made any requests
    students_no_requests = Student.query.filter(~Student.requests.any()).all()


    return render_template(
        "admin_portal.html",
        user=current_user,
        supervisors=supervisors_data,
        students=students_data,
        no_supervisor=students_no_supervisor,
        no_requests=students_no_requests,
        accepted_students=accepted_students
    )


#allowing supervisors to accept/reject students
@views.route("decision", methods=["POST"])
def decision():
    student_id = request.form.get("student_id")
    action = request.form.get("action")
    accept_count = request.form.get("accept_count")
    if accept_count:
        accept_count = int(accept_count)

    application = Request.query.filter_by(
        supervisor_id=current_user.id, student_id=student_id
    ).first()
    if application:
        if action == "accept":
            if current_user.numAccepting > accept_count:
                # check if this request is still pending
                if application.status != "pending":
                    flash(
                        "Student cannot be accepted. Another supervisor may have accepted this student already",
                        category="error",
                    )
                else:
                    # make all other requests from this student unavailable
                    remainders = Request.query.filter_by(
                        student_id=student_id, status="pending"
                    ).all()
                    for remainder in remainders:
                        remainder.status = "unavailable"
                    application.status = "accepted"
                    db.session.commit()
            else:
                flash(
                    "Acceptence limit reached (please increase acceptence number to take on more students)",
                    category="error",
                )
        elif action == "reject":
            application.status = "rejected"
            db.session.commit()
        elif action == 'application':
            student = Student.query.filter_by(id=student_id).first()
            if student:
                return send_file(student.application, as_attachment=True)

    return redirect(url_for("views.supervisor_portal"))


#allows students and supervisors to undo requests and accepting/rejecting
@views.route('undo', methods=['POST'])
def undo():
    #for students
    if isinstance(current_user, Student):
        supervisor_id = request.form.get("supervisor_id")
        row = Request.query.filter_by(student_id=current_user.id, supervisor_id=supervisor_id).first()

        if row:
            db.session.delete(row)
            db.session.commit()

        return redirect(url_for("views.student_portal"))
    #for supervisors
    else:
        student_id = request.form.get("student_id")
        row = Request.query.filter_by(student_id=student_id, supervisor_id=current_user.id).first()
        
        if row:
            
            #making all requests available if they undo
            rows = Request.query.filter_by(student_id=student_id).all()
            for req in rows:
                req.status = "pending"

            db.session.commit()

        return redirect(url_for('views.supervisor_portal'))

#students uploading their applications
@views.route('upload', methods=['POST'])
def upload():
    if not isinstance(current_user, Student):
        return "No access"

    if not os.path.exists(UPLOAD_PATH):
        os.makedirs(UPLOAD_PATH)

    file = request.files['file']

    if file and file.filename:
        if file.filename[-4:] != '.pdf':
            flash('Only PDFs are accepted', category='error')
        else:
            filename = secure_filename(str(current_user.ulID) + file.filename[-4:])
            filepath = os.path.join('website/' + UPLOAD_PATH, filename)
            upload_filepath = os.path.join(UPLOAD_PATH, filename)
            #I don't know why but the path adds an extra "website/" when
            #it is uploaded to the database, hence the second filepath
            #which is the one that gets put into the database

            file.save(filepath)
            current_user.application = upload_filepath
            db.session.commit()
            flash("Application submitted", category='success')
    else:
        flash("No file uploaded", category='error')

    return redirect(url_for('views.student_portal'))


#for admin when changing the limit of a supervisor
@views.route('changeLimit', methods=['POST'])
def changeLimit():
    if not isinstance(current_user, Admin):
        return "No Access", 403

    supervisor_id = request.form.get("supervisor")
    limit = request.form.get("numAccepting")

    sup_to_change = Supervisor.query.filter_by(id=supervisor_id).first()
    if sup_to_change:
        sup_to_change.numAccepting = limit
        db.session.commit()

    return redirect(url_for('views.admin_portal'))

#admin: for changing the min and max students a supervisor can accept
@views.route('minmax', methods=['POST']) 
def minmax():
    if not isinstance(current_user, Admin):
        return 'No Access', 403

    min = request.form.get('min')
    max = request.form.get('max')

    current_user.maxStudents = max
    current_user.minStudents = min
    db.session.commit()

    return redirect(url_for('views.admin_portal'))

#printing csv of the supervisor matches
@views.route('matches', methods=['POST', 'GET'])
def matches():
    if not isinstance(current_user, Admin): return 'No Access', 403

    requests = (   db.session.query(
        Student.firstName, Student.lastName, Student.ulID,
        Supervisor.firstName, Supervisor.lastName
        ).join(Request, Request.student_id == Student.id)
        .join(Supervisor, Request.supervisor_id == Supervisor.id)
        .filter(Request.status == 'accepted')
        .all()
    )

    si = StringIO()
    writer = csv.writer(si)

    writer.writerow(['Student_Name', 'Student_ID', 'Supervisor Name'])

    for studFirst, studLast, studID, supFirst, supLast in requests:
        writer.writerow([
            f'{studFirst} {studLast}',
            f'{studID}',
            f'{supFirst} {supLast}'
        ])

    output = Response(si.getvalue(), mimetype='text/csv')
    output.headers['Content-Disposition'] = 'attachment; filename=accepted_requests.csv'

    return output

#uploads student csv to the server
@views.route('/csv', methods=['POST'])
def upload_csv():
    if not isinstance(current_user, Admin): return 'No Access', 403

    
    if not os.path.exists(STUDENT_CSV_PATH):
        os.makedirs(STUDENT_CSV_PATH)

    file = request.files['file']

    if file and file.filename:
        filename = secure_filename(file.filename)
        if filename[-4:] != '.csv':
            flash('File uploaded is not a csv file', category='error')
        else:
            #TODO: search first line for the header
            filepath = os.path.join(STUDENT_CSV_PATH, "students.csv")

            file.save(filepath)
            current_user.application = filepath
            db.session.commit()
            flash("New student CSV uplaoded", category='success')
    else:
        flash("No file uploaded", category='error')

    return redirect(url_for('views.admin_portal'))


#deletes all students in the database
@views.route('/delete_all', methods=['POST'])
def delete_all():
    if not isinstance(current_user, Admin): return 'No Access', 403

    db.session.query(Student).delete()

    return redirect(url_for('views.admin_portal'))
