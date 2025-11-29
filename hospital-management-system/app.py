from flask import Flask, render_template, request, redirect,  url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user 
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.orm import aliased

from extensions import db
from models import User, Appointment, Doctor, Department, Treatment, DoctorAvailability
from datetime import date, timedelta, datetime

TIME_SLOTS = [
    "09:00 AM - 10:00 AM",
    "10:00 AM - 11:00 AM",
    "11:00 AM - 12:00 PM",
    "02:00 PM - 03:00 PM",
    "03:00 PM - 04:00 PM",
    "04:00 PM - 05:00 PM"
]


app = Flask(__name__)

#Config
app.config['SECRET_KEY'] = 'mysupersecretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hospital.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

#Database
db.init_app(app)

#Login-Manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


#Routes
#Login route
@app.route('/', methods=['GET','POST'])
def login():
    if current_user.is_authenticated:
        if current_user.role == "admin":
            return redirect(url_for('admin_dashboard'))
        elif current_user.role == "doctor":
            return redirect(url_for('doctor_dashboard'))
        else:
            return redirect(url_for('patient_dashboard'))
        
    if request.method == "POST":
        email = request.form['email']
        password = request.form['password']

        #Find user by email
        user = User.query.filter_by(email=email).first()

        if not user:
            flash("No account found with that email","danger")
            return redirect(url_for('login'))
        
        #Check password
        if not check_password_hash(user.password, password):
            flash("Incorrect password. Please try again.","danger")
            return redirect(url_for('login'))
        
        #Log user in
        login_user(user)
        flash("Logged in successfully!", "success")

        #Role-based redirection
        if user.role == "admin":
            return redirect(url_for('admin_dashboard'))
        elif user.role == "doctor":
            return redirect(url_for('doctor_dashboard'))
        else:
            return redirect(url_for('patient_dashboard'))
    return render_template('login.html')


#Register route
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == "POST":

        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        gender = request.form['gender']
        age = request.form['age']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        # Email already existing
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash("Email already registered!","danger")
            return redirect(url_for('register'))
        
        #Password Match
        if password != confirm_password:
            flash("Passwords do not match!","danger")
            return redirect(url_for('register'))
        
        #Hashing password
        hashed_password = generate_password_hash(password)

        #Create User
        new_user = User( 
            name = name,
            email = email,
            phone = phone,
            gender = gender,
            age = age,
            password = hashed_password,
            role = "patient"
        )

        #Save to Db
        db.session.add(new_user)
        db.session.commit()

        flash("Account Created Successfully! Please login.","success")
        return redirect(url_for('login'))

    return render_template('register.html')

#Admin Dash Route
@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != "admin":
        flash("Unauthorized access!","danger")
        return redirect(url_for('login'))
    
    doctor_count = User.query.filter_by(role="doctor", is_active=True).count()
    patient_count = User.query.filter_by(role="patient", is_active=True).count()
    appointment_count = Appointment.query.count()

    return render_template(
        "admin/dashboard.html",
        doctor_count = doctor_count,
        patient_count = patient_count,
        appointment_count = appointment_count
        )

#Admin-Doctor buttons
@app.route('/admin/doctors')
@login_required
def admin_view_doctors():
    if current_user.role != "admin":
        flash("Unauthorized access!","danger")
        return redirect(url_for('login'))
    
    doctors = Doctor.query.join(User).filter(User.is_active==True).all()
    return render_template("admin/doctors.html", doctors=doctors)

@app.route('/admin/doctors/add', methods = ['GET', 'POST'])
@login_required
def admin_add_doctors():
    if current_user.role != "admin":
        flash("Unauthorized access!","danger")
        return redirect(url_for('login'))
    
    departments = Department.query.all()

    if request.method == "POST":
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        gender = request.form['gender']
        age = request.form['age']
        specialization = request.form['specialization']
        department_id = request.form['department_id']

        #Check if email exists
        existing = User.query.filter_by(email=email).first()
        if existing:
            flash("Email already in use!","danger")
            return redirect(url_for('admin_add_doctors'))

        #Create doctors' user account
        user = User(
            name=name,
            email=email,
            phone=phone,
            gender=gender,
            age=age,
            password=generate_password_hash("doctor123"),
            role="doctor"
            )
        db.session.add(user)
        db.session.commit()

        #Create doctor profile
        doctor = Doctor(
            specialization=specialization,
            department_id=department_id,
            user_id=user.id
        )
        db.session.add(doctor)
        db.session.commit()

        flash("Doctor added successfully!","success")
        return redirect(url_for('admin_view_doctors'))
    return render_template("admin/add_doctors.html", departments=departments)

@app.route('/admin/doctors/edit/<int:doctor_id>', methods = ['GET', 'POST'])
@login_required
def admin_edit_doctors(doctor_id):
    if current_user.role != "admin":
        flash("Unauthorized access!","danger")
        return redirect(url_for('login'))
    
    doctor = Doctor.query.get_or_404(doctor_id)
    departments = Department.query.all()

    if request.method == "POST":
        doctor.user.name = request.form['name']
        doctor.user.email = request.form['email']
        doctor.user.phone = request.form['phone']
        doctor.user.gender = request.form['gender']
        doctor.user.age = request.form['age']
        doctor.specialization = request.form['specialization']
        doctor.department_id = request.form['department_id']

        db.session.commit()

        flash("Doctor updated successfully!", "success")
        return redirect(url_for('admin_view_doctors'))

    return render_template("admin/edit_doctors.html", doctor=doctor, departments=departments)

@app.route('/admin/doctors/delete/<int:doctor_id>', methods = ['GET', 'POST'])
@login_required
def admin_delete_doctors(doctor_id):
    if current_user.role != "admin":
        flash("Unauthorized access!","danger")
        return redirect(url_for('login'))
    
    doctor = Doctor.query.get_or_404(doctor_id)

    doctor.user.is_active = False

    db.session.commit()

    flash("Doctor removed/blacklisted successfully!","success")
    return redirect(url_for('admin_view_doctors'))


#Admin-Patient buttons
@app.route('/admin/patients')
@login_required
def admin_view_patients():
    if current_user.role != "admin":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))
    
    search = request.args.get('search','')
    if search:
        patients = User.query.filter(
            User.role == "patient",
            User.is_active == True,
            (
                User.name.ilike(f"%{search}%") |
                User.email.ilike(f"%{search}%") |
                User.phone.ilike(f"%{search}%") 
                )
        ).all()
    else:
        patients = User.query.filter_by(role="patient", is_active=True).all()

    return render_template("admin/patients.html",patients=patients)

@app.route('/admin/patients/<int:user_id>')
@login_required
def admin_view_patient_details(user_id):
    if current_user.role != "admin":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))
    
    patient=User.query.get_or_404(user_id)
    return render_template("admin/patient_details.html", patient = patient)

@app.route('/admin/patients/delete/<int:user_id>')
@login_required
def admin_delete_patient(user_id):
    if current_user.role != "admin":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))
    
    patient=User.query.get_or_404(user_id)
    patient.is_active = False

    db.session.commit()
    flash("Patient removed successfully!","success")

    return redirect(url_for('admin_view_patients'))
    

#Admin-Appointment buttons
@app.route('/admin/appointments')
@login_required
def admin_view_appointments():
    if current_user.role != "admin":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    doctor_name = request.args.get('doctor_name', '')
    patient_name = request.args.get('patient_name', '')
    date_filter = request.args.get('date', '')

    doctor_user = aliased(User)
    patient_user = aliased(User)

    query = Appointment.query \
    .join(Doctor, Appointment.doctor_id == Doctor.id) \
    .join(doctor_user, doctor_user.id == Doctor.user_id) \
    .join(patient_user, patient_user.id == Appointment.patient_id)


    if doctor_name:
        query = query.filter(doctor_user.name.ilike(f"%{doctor_name}%"))

    if patient_name:
      query = query.filter(patient_user.name.ilike(f"%{patient_name}%"))

    if date_filter:
        query = query.filter(Appointment.date == date_filter)
    
    query = query.order_by(Appointment.date, Appointment.time)
    appointments = query.all()

    return render_template("admin/appointments.html", appointments=appointments)

@app.route('/admin/appointments/cancel/<int:appointment_id>')
@login_required
def admin_cancel_appointment(appointment_id):
    if current_user.role != "admin":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    appointment = Appointment.query.get_or_404(appointment_id)

    appointment.status = "cancelled"
    db.session.commit()

    flash("Appointment was cancelled successfully!", "success")
    return redirect(url_for('admin_view_appointments'))


#Doctor Dash
@app.route('/doctor/dashboard')
@login_required
def doctor_dashboard():
    if current_user.role != 'doctor':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))  

    doctor = Doctor.query.filter_by(user_id=current_user.id).first()

    if not doctor:
        flash("Doctor profile not found.", "danger")
        return redirect(url_for('login'))

    today = date.today()
    week_end = today + timedelta(days=7)

    appointments = (
        Appointment.query
        .filter(
            Appointment.doctor_id == doctor.id,
            Appointment.date >= today,
            Appointment.date <= week_end,
            Appointment.status != "cancelled"
        )
        .order_by(Appointment.date, Appointment.time)
        .all()
    )

    patients = (
        User.query
        .join(Appointment, Appointment.patient_id == User.id)
        .filter(Appointment.doctor_id == doctor.id)
        .distinct()
        .all()
    )

    return render_template(
        'doctor/dashboard.html',
        doctor=doctor,
        appointments=appointments,
        patients=patients,
        today=today
    )


#Doctor-buttons
@app.route('/doctor/appointment/<int:appointment_id>/status', methods=['POST'])
@login_required
def doctor_update_status(appointment_id):
    if current_user.role != "doctor":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    appointment = Appointment.query.get_or_404(appointment_id)

    new_status = request.form['status']
    appointment.status = new_status

    db.session.commit()
    flash("Appointment status updated!", "success")
    return redirect(url_for('doctor_dashboard'))

@app.route('/doctor/appointment/<int:appointment_id>')
@login_required
def doctor_appointment_details(appointment_id):
    if current_user.role != "doctor":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    appointment = Appointment.query.get_or_404(appointment_id)

    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    if appointment.doctor_id != doctor.id:
        flash("You are not authorized to view this appointment.", "danger")
        return redirect(url_for('doctor_dashboard'))

    return render_template('doctor/appointment_details.html', appointment=appointment)

@app.route('/doctor/appointment/<int:appointment_id>/treatment', methods=['GET', 'POST'])
@login_required
def doctor_add_treatment(appointment_id):
    if current_user.role != "doctor":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    appointment = Appointment.query.get_or_404(appointment_id)

    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    if appointment.doctor_id != doctor.id:
        flash("You are not authorized to add treatment to this appointment.", "danger")
        return redirect(url_for('doctor_dashboard'))

    if request.method == "POST":
        diagnosis = request.form['diagnosis']
        prescription = request.form['prescription']
        notes = request.form['notes']

        #Update treatment
        if appointment.treatment:
            appointment.treatment.diagnosis = diagnosis
            appointment.treatment.prescription = prescription
            appointment.treatment.notes = notes

        #Create treatment
        else:
            treatment = Treatment(
                appointment_id=appointment.id,
                diagnosis=diagnosis,
                prescription=prescription,
                notes=notes
            )
            db.session.add(treatment)

        db.session.commit()

        flash("Treatment information saved successfully!", "success")
        return redirect(url_for('doctor_appointment_details', appointment_id=appointment.id))

    return render_template("doctor/add_treatment.html", appointment=appointment)

@app.route('/doctor/patient/<int:patient_id>/history')
@login_required
def doctor_patient_history(patient_id):
    if current_user.role != "doctor":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    patient = User.query.get_or_404(patient_id)

    history = Appointment.query \
        .filter_by(patient_id=patient_id) \
        .order_by(Appointment.date.desc(), Appointment.time.desc()) \
        .all()

    return render_template("doctor/patient_history.html", patient=patient, history=history)

@app.route('/doctor/availability', methods=['GET', 'POST'])
@login_required
def doctor_availability():
    if current_user.role != 'doctor':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    doctor = Doctor.query.filter_by(user_id=current_user.id).first()

    days = [(date.today() + timedelta(days=i)) for i in range(7)]

    existing = DoctorAvailability.query.filter_by(doctor_id=doctor.id).all()
    existing_slots = {(av.date, av.time_slot) for av in existing}

    return render_template(
        "doctor/availability.html",
        doctor=doctor,
        days=days,
        slots=TIME_SLOTS,
        existing_slots=existing_slots
    )

@app.route('/doctor/availability/save', methods=['POST'])
@login_required
def save_availability():
    if current_user.role != 'doctor':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    doctor = Doctor.query.filter_by(user_id=current_user.id).first()

    DoctorAvailability.query.filter_by(doctor_id=doctor.id).delete()

    selected_slots = request.form.getlist("availability")

    if not selected_slots:
        flash("No slots selected. Your availability has been cleared.", "info")

    for item in selected_slots:
        date_str, slot = item.split("||")
        avail = DoctorAvailability(
            doctor_id=doctor.id,
            date=date.fromisoformat(date_str),
            time_slot=slot
        )
        db.session.add(avail)

    db.session.commit()
    flash("Availability updated successfully!", "success")
    return redirect(url_for('doctor_availability'))



#Patient Dash
@app.route('/patient/dashboard')
@login_required
def patient_dashboard():
    if current_user.role != "patient":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    departments = Department.query.all()
    doctors = Doctor.query.join(User).filter(User.is_active == True).all()

    today = date.today()

    upcoming = Appointment.query.filter(
            Appointment.patient_id == current_user.id,
            Appointment.date >= today).order_by(Appointment.date, Appointment.time).all()

    past = Appointment.query.filter(
            Appointment.patient_id == current_user.id,
            Appointment.date < today).order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    
    return render_template(
        "patient/dashboard.html",
        departments=departments,
        doctors=doctors,
        upcoming = upcoming,
        past = past
    )

@app.route('/patient/doctor/<int:doctor_id>/availability')
@login_required
def patient_view_availability(doctor_id):
    if current_user.role != "patient":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    doctor = Doctor.query.get_or_404(doctor_id)

    today = date.today()
    days = [(today + timedelta(days=i)) for i in range(7)]

    availability = DoctorAvailability.query.filter_by(doctor_id=doctor.id).all()
    available_slots = {(a.date, a.time_slot) for a in availability}

    return render_template(
        "patient/view_availability.html",
        doctor=doctor,
        days=days,
        slots=TIME_SLOTS,
        available_slots=available_slots
    )

@app.route('/patient/book/<int:doctor_id>/<date>/<path:slot>')
@login_required
def patient_book_appointment(doctor_id, date, slot):
    if current_user.role != "patient":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    doctor = Doctor.query.get_or_404(doctor_id)

    appt_date = datetime.strptime(date, "%Y-%m-%d").date()

    time_str = slot.split(" - ")[0]
    appt_time = datetime.strptime(time_str, "%I:%M %p").time()

    #Avoid double booking
    existing = Appointment.query.filter_by(
        doctor_id=doctor.id,
        date=appt_date,
        time=appt_time
    ).first()

    if existing:
        flash("This slot has already been booked. Please pick another.", "danger")
        return redirect(url_for('patient_view_availability', doctor_id=doctor.id))

    #Avoid booking appointments with diff doctors in same time slots
    user_existing = Appointment.query.filter_by(
        patient_id=current_user.id,
        date=appt_date,
        time=appt_time
    ).first()

    if user_existing:
        flash("You already have another appointment at this time!", "danger")
        return redirect(url_for('patient_view_availability', doctor_id=doctor.id))

    #Create new appointment
    new_appt = Appointment(
        patient_id=current_user.id,
        doctor_id=doctor.id,
        date=appt_date,
        time=appt_time,
        status="booked"
    )

    db.session.add(new_appt)
    db.session.commit()

    flash("Appointment booked successfully!", "success")
    return redirect(url_for('patient_dashboard'))

@app.route('/patient/appointment/cancel/<int:appointment_id>')
@login_required
def patient_cancel_appointment(appointment_id):
    if current_user.role != "patient":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    appt = Appointment.query.get_or_404(appointment_id)

    if appt.patient_id != current_user.id:
        flash("You are not allowed to cancel this appointment!", "danger")
        return redirect(url_for('patient_dashboard'))

    appt.status = "cancelled"
    db.session.commit()

    flash("Appointment cancelled successfully!", "success")
    return redirect(url_for('patient_dashboard'))

@app.route('/patient/profile', methods=['GET', 'POST'])
@login_required
def patient_profile():
    if current_user.role != "patient":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    patient = current_user  # User object

    if request.method == "POST":
        patient.name = request.form['name']
        patient.phone = request.form['phone']
        patient.gender = request.form['gender']
        patient.age = request.form['age']
        patient.email = request.form['email']

        db.session.commit()
        flash("Profile updated successfully!", "success")
        return redirect(url_for('patient_dashboard'))

    return render_template("patient/profile.html", patient=patient)





@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Logged out successfully.", "success")
    return redirect(url_for('login'))

#Admin creation
def create_admin():
    admin_email = "admin@hms.com"

    existing_admin = User.query.filter_by(email=admin_email).first()
    if existing_admin:
        return #Admin already exists
    
    admin_user = User(
        name = "Admin",
        email = admin_email,
        phone = "0000000000",
        gender = "Female",
        age = "20",
        password = generate_password_hash("admin123"),
        role = "admin",
        )
    
    db.session.add(admin_user)
    db.session.commit()

def create_departments():
    default_departments = [
        ("Cardiology", "Heart and cardiovascular treatments"),
        ("Neurology", "Brain and nervous system"),
        ("Orthopedics", "Bone, joint, and spine care"),
        ("Pediatrics", "Child health treatment"),
        ("Dermatology", "Skin and hair-related treatment"),
        ("General Medicine", "Primary care and general checkups")
    ]

    for name, desc in default_departments:
        existing = Department.query.filter_by(name=name).first()
        if not existing:
            dept = Department(name=name, description=desc)
            db.session.add(dept)
    
    db.session.commit()
    print("Default Departments Added!")


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_admin()
        create_departments()

    app.run(debug = True)






