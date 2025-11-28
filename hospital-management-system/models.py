from flask_login import UserMixin
from extensions import db
from datetime import datetime

class User(db.Model, UserMixin):
    __tablename__ = "user"

    id = db.Column(db.Integer, primary_key = True)
    name = db.Column(db.String(100), nullable = False)
    email = db.Column(db.String(100), nullable = False, unique = True)
    phone = db.Column(db.String(120), nullable = False)
    gender = db.Column(db.String(20), nullable = False)
    age = db.Column(db.Integer,nullable = False)
    password = db.Column(db.String(200), nullable = False)

    #ROLE : admin/ doctor/ patient
    role = db.Column(db.String(20), nullable = False, default = "patient")
    
    #relationship(one to one)
    doctor_profile = db.relationship("Doctor", backref = "user", uselist = False)


class Department(db.Model):
    __tablename__ = "department"

    id = db.Column(db.Integer, primary_key = True)
    name = db.Column(db.String(100), nullable = False)
    description = db.Column(db.Text)

    #relationship(one to many)
    doctors = db.relationship("Doctor",backref = "department", lazy = True)

class Doctor(db.Model):
    __tablename__ = "doctor"
    id = db.Column(db.Integer, primary_key = True)
    specialization = db.Column(db.String(200), nullable = False)
    availability = db.Column(db.String(200))

    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable = False)

    department_id = db.Column(db.Integer, db.ForeignKey('department.id'))

    #relationship(one to many)
    appointment_id = db.relationship("Appointment", backref = "doctor", lazy=True)


class Appointment(db.Model):
    __tablename__ = "appointment"

    id = db.Column(db.Integer, primary_key = True)
    patient_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable = False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable = False)
    date = db.Column(db.String(100), nullable = False)
    time = db.Column(db.String(100), nullable = False)
    status = db.Column(db.String(20), nullable = False, default = "booked")

    treatment = db.relationship("Treatment", backref = "apppintment", uselist = False)


class Treatment(db.Model):
    __tablename__ = "treatment"

    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointment.id'))
    diagnosis = db.Column(db.Text)
    prescription = db.Column(db.Text)
    notes = db.Column(db.Text)
    date_added = db.Column(db.DateTime, default = datetime.utcnow)
