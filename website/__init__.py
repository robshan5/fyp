from os import path

from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
DB_NAME = "fyp_requests.db"


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = " asdjklfashdfkjashdf"
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_NAME}"
    db.init_app(app)

    from .auth import auth
    from .views import views

    app.register_blueprint(views, url_prefix="/")
    app.register_blueprint(auth, url_prefix="/")

    from .models import Admin, Request, Student, Supervisor

    create_database(app)

    login_manager = LoginManager()
    login_manager.login_view = "auth.login"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_key):
        role, id = user_key.split(":")
        id = int(id)

        if role == "student":
            return Student.query.get(int(id))
        elif role == "supervisor":
            return Supervisor.query.get(int(id))
        elif role == "admin":
            return Admin.query.get(int(id))

    return app


def create_database(app):
    if not path.exists("website/" + DB_NAME):
        with app.app_context():
            db.create_all()
        print("Database Created!")
