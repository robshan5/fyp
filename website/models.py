from flask_login import UserMixin
from sqlalchemy.orm import backref
from sqlalchemy.sql import func

from . import db


class Request(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    supervisor_id = db.Column(db.Integer, db.ForeignKey("supervisor.id"))
    date = db.Column(db.DateTime(timezone=True), default=func.now())
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"))
    status = db.Column(db.String(150), default="pending")


class Student(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    ulID = db.Column(db.String(8), unique=True, nullable=False)
    firstName = db.Column(db.String(150))
    lastName = db.Column(db.String(150))
    password = db.Column(db.String(150))
    requests = db.relationship("Request", lazy=True, cascade="all, delete-orphan")
    application = db.Column(db.String(200))

    def get_id(self):
        return f"student:{self.id}"


class Supervisor(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    ulID = db.Column(db.String(8), unique=True)
    firstName = db.Column(db.String(150))
    lastName = db.Column(db.String(150))
    password = db.Column(db.String(150))
    about = db.Column(db.String(500), default="")
    requests = db.relationship("Request", lazy=True, cascade="all, delete-orphan")
    numAccepting = db.Column(db.Integer, default=0)

    def get_id(self):
        return f"supervisor:{self.id}"


class Admin(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    ulID = db.Column(db.String(150), unique=True)
    firstName = db.Column(db.String(150))
    lastName = db.Column(db.String(150))
    password = db.Column(db.String(150))
    maxStudents = db.Column(db.Integer, default=0)
    minStudents = db.Column(db.Integer, default=0)

    def get_id(self):
        return f"admin:{self.id}"
