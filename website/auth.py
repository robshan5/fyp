import numpy as np
import pandas as pd
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from . import db
from .models import Admin, Student, Supervisor

auth = Blueprint("auth", __name__)


@auth.route("/")
def home():
    return redirect(url_for("auth.login"))


@auth.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        id = request.form.get("id")
        password = request.form.get("password")

        if id == None:
            flash("No ID entered", category="error")
        else:
            user = Student.query.filter_by(ulID=id).first()
            if not user:
                user = Supervisor.query.filter_by(ulID=id).first()
            if not user:
                user = Admin.query.filter_by(ulID=id).first()

            if user and password:
                if check_password_hash(user.password, password):
                    flash("Logged In Successfully", category="success")
                    login_user(user, remember=True)
                    return choose_portal(user)
                else:
                    flash("Incorrect login details. If you have forgotten your password, please email your FYP coordinator", category="error")

    return render_template("login.html", user=current_user)


@auth.route("/sign-up", methods=["GET", "POST"])
def signUp():
    if request.method == "POST":
        id = request.form.get("id")
        firstName = request.form.get("firstName")
        lastName = request.form.get("lastName")
        role = request.form.get("role")
        password = request.form.get("password")

        user = Student.query.filter_by(ulID=id).first()
        sup_user = Supervisor.query.filter_by(ulID=id).first()
        admin = Admin.query.filter_by(ulID=id).first()

        if user or sup_user or admin:
            flash("ID is already signed up", category="error")
        elif id:
            if len(id) != 8 or not id.isdigit():
                flash("Invalid ID", category="error")
            elif password:
                new_user = Student()
                if role == "supervisor":
                    new_user = Supervisor()

                if role == "admin":
                    new_user = Admin()

                new_user.ulID = id
                new_user.firstName = firstName
                new_user.lastName = lastName
                new_user.password = generate_password_hash(
                    password, method="pbkdf2:sha256"
                )
                db.session.add(new_user)
                db.session.commit()
                flash("Account Created!", category="success")
                return choose_portal(current_user)

    return render_template("signUp.html", user=current_user)


# for students only, this is the public sign up section
@auth.route("/student-sign-up", methods=["GET", "POST"])
def studentSignUp():
    if request.method == "POST":
        id = request.form.get("id")
        firstName = request.form.get("firstName")
        lastName = request.form.get("lastName")
        password = request.form.get("password")

        user = Student.query.filter_by(ulID=id).first()

        # check if the first and last name and ID are in the db
        df = pd.read_csv('website/static/students.csv', dtype={
                'firstName': 'string',
                'lastName': 'string',
                'id': 'string'
        })

        result = df[(df["id"] == id) & (df['firstName'] == firstName) & (df['lastName'] == lastName)]

        if result.empty:
            flash("User not in the database", category="error")
            return render_template("signUp.html", user="students")

        if user:
            flash("ID is already signed up", category="error")
        elif id:
            if len(id) != 8 or not id.isdigit():
                flash("Invalid ID", category="error")
            elif password:
                new_user = Student()

                new_user.ulID = id
                new_user.firstName = firstName
                new_user.lastName = lastName
                new_user.password = generate_password_hash(
                    password, method="pbkdf2:sha256"
                )
                db.session.add(new_user)
                db.session.commit()
                flash("Account Created!", category="success")
                login_user(new_user, remember=True)
                return choose_portal(current_user)

    return render_template("signUp.html", user="students")

@auth.route('/change_password', methods=['POST', 'GET'])
@login_required
def change_password():
    if not isinstance(current_user, Admin):
        return "No Access", 403
    
    if request.method == 'POST':
        id = request.form.get('id')
        password = request.form.get('password')

        user_to_change = Student.query.filter_by(ulID=id).first()

        if not user_to_change:
            user_to_change = Supervisor.query.filter_by(ulID=id).first()

        if user_to_change and password:
            user_to_change.password = generate_password_hash(
                password, method='pbkdf2:sha256'
            )
            db.session.commit()
            flash('User password changed', category='success')
            return render_template('admin_portal.html', user=current_user)

    return render_template('change_password.html', user=current_user)


@auth.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))


def choose_portal(user):
    if isinstance(user, Student):
        return redirect(url_for("views.student_portal"))
    elif isinstance(user, Supervisor):
        return redirect(url_for("views.supervisor_portal"))
    elif isinstance(user, Admin):
        return redirect(url_for("views.admin_portal"))
    else:
        return "user not found", 403
