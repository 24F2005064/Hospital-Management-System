from flask_login import UserMixin
from extensions import db

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key = True)
    name = db.Column(db.String(100), nullable = False)
    email = db.Column(db.String(100), nullable = False, unique = True)
    phone = db.Column(db.String(120), nullable = False)
    gender = db.Column(db.String(20), nullable = False)
    age = db.Column(db.Integer,nullable = False)
    password = db.Column(db.String(200), nullable = False)

    #ROLE : admin/ doctor/ patient
    role = db.Column(db.String(20), nullable = False, default = "patient")
    