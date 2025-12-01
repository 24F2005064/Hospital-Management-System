from flask import Flask, render_template, request, redirect,  url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user 
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from sqlalchemy.orm import aliased

from extensions import db
from models import User, Appointment, Doctor, Department, Treatment, DoctorAvailability
from datetime import date, timedelta, datetime

TIME_SLOTS = [
    "08:00 AM - 09:00 AM",
    "09:00 AM - 10:00 AM",
    "10:00 AM - 11:00 AM",
    "11:00 AM - 12:00 PM",
    "03:00 PM - 04:00 PM",
    "04:00 PM - 05:00 PM",
    "05:00 PM - 06:00 PM",
    "06:00 PM - 07:00 PM",
]

DEPARTMENT_TESTS = {
    "Cardiology": [
        "ECG",
        "Echocardiography (2D Echo)",
        "Stress Test (TMT)",
        "Holter Monitoring",
        "Lipid Profile",
        "Troponin Test",
        "Cardiac MRI",
        "CT Coronary Angiography",
        "Blood Pressure Test"
    ],
    
    "Neurology": [
        "EEG",
        "MRI Brain",
        "CT Brain",
        "Nerve Conduction Study (NCS)",
        "EMG",
        "Lumbar Puncture (CSF Test)",
        "Carotid Doppler",
        "Evoked Potentials"
    ],
    
    "Orthopedics": [
        "X-Ray",
        "MRI (Spine/Joints)",
        "CT Scan",
        "Bone Density Test (DEXA)",
        "Arthroscopy (Diagnostic)",
        "Calcium & Vitamin D Test",
        "Rheumatoid Factor Test"
    ],
    
    "Pediatrics": [
        "Complete Blood Count (CBC)",
        "Pediatric Growth Chart",
        "Vaccination Screening Tests",
        "Allergy Test",
        "Newborn Screening Panel",
        "Thyroid Test",
        "Stool & Urine Routine"
    ],
    
    "Dermatology": [
        "Skin Patch Test",
        "Skin Biopsy",
        "Dermatoscopy",
        "Fungal Culture (KOH Test)",
        "Allergy Test",
        "Hair Fall Test (Ferritin, Vitamin D)"
    ],
    
    "General Medicine": [
        "Complete Blood Count (CBC)",
        "Urine Routine",
        "Thyroid Profile (TSH, T3, T4)",
        "Blood Sugar Test (FBS, PP, HbA1C)",
        "Liver Function Test (LFT)",
        "Kidney Function Test (KFT)",
        "Lipid Profile"
    ],
    
    "ENT": [
        "Hearing Test (Audiometry)",
        "Tympanometry",
        "Nasal Endoscopy",
        "Throat Endoscopy",
        "CT Scan of Sinuses",
        "Allergy Test",
        "Laryngoscopy"
    ],
    
    "Urology": [
        "Urine Routine & Culture",
        "Kidney Function Test (KFT)",
        "Ultrasound KUB",
        "PSA Test",
        "CT Urogram",
        "Uroflowmetry",
        "Semen Analysis",
        "Cystoscopy"
    ],
    
    "Gastroenterology": [
        "Endoscopy",
        "Colonoscopy",
        "Ultrasound Abdomen",
        "Liver Function Test (LFT)",
        "Stool Test",
        "H. Pylori Test",
        "Fibroscan",
        "Amylase & Lipase"
    ],
    
    "Nephrology": [
        "Kidney Function Test (KFT)",
        "25-Hour Urine Protein",
        "Electrolytes Test",
        "Urine Routine",
        "Renal Ultrasound",
        "Creatinine Clearance",
        "Renal Biopsy"
    ],
    
    "Oncology": [
        "Biopsy",
        "Tumor Markers",
        "PET-CT Scan",
        "Bone Marrow Biopsy",
        "MRI/CT Scan",
        "Genetic Mutation Test",
        "Immunohistochemistry (IHC)"
    ],
    
    "Gynecology": [
        "Ultrasound (Pelvic/Abdomen)",
        "Pap Smear",
        "Pelvic Exam",
        "Pregnancy Test (β-hCG)",
        "Hormone Profile",
        "Breast Ultrasound/Mammogram",
        "HSG (Fallopian Tube Test)"
    ]
}


app = Flask(__name__)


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
        
        if not user.is_active:
            flash("Your account has been suspended / blacklisted.", "danger")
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
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    # Get search query
    search = request.args.get("search", "")

    # Filter doctors
    doctor_query = (
        User.query
            .join(Doctor, Doctor.user_id == User.id)
            .join(Department, Department.id == Doctor.department_id)
            .filter(User.role == "doctor", User.is_active == True)
    )

    if search:
        doctor_query = doctor_query.filter(
            (User.name.ilike(f"%{search}%")) |
            (User.email.ilike(f"%{search}%")) |
            (Department.name.ilike(f"%{search}%"))
        )
    doctors = doctor_query.all()

    # Filter patients
    patient_query = User.query.filter_by(role="patient", is_active=True)
    if search:
        patient_query = patient_query.filter(
            (User.name.ilike(f"%{search}%")) |
            (User.email.ilike(f"%{search}%")) |
            (User.phone.ilike(f"%{search}%"))
        )
    patients = patient_query.all()

    # Upcoming Appointments
    today = date.today()
    week_end = today + timedelta(days=7)

    appointments = Appointment.query \
        .join(Doctor) \
        .join(User, User.id == Appointment.patient_id) \
        .filter(
            Appointment.date >= today,
            Appointment.date <= week_end,
            Appointment.status!="cancelled",
            Appointment.status!="completed",
        ).order_by(Appointment.date,Appointment.slot).all()

    return render_template(
        "admin/dashboard.html",
        doctors=doctors,
        patients=patients,
        appointments=appointments,
        search=search
    )

#Admin-Doctor buttons
@app.route('/admin/doctors/add', methods=['GET', 'POST'])
@login_required
def admin_add_doctors():
    if current_user.role != "admin":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    departments = Department.query.all()

    if request.method == "POST":
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        gender = request.form['gender']
        age = request.form['age']
        password = request.form['password']
        department_id = request.form['department_id']
        specialization = request.form['specialization']

        experience = request.form.get("experience")
        qualification = request.form.get("qualification")
        bio = request.form.get("bio")

        fee_raw = request.form.get("fee")
        fee = int(fee_raw) if fee_raw else None

        license_no = request.form.get("license_no")

        # Photo upload
        photo_file = request.files.get("photo")
        if photo_file and photo_file.filename != "":
            if not photo_file.filename.lower().endswith((".png", ".jpg", ".jpeg")):
                flash("Only PNG and JPG/JPEG images are allowed!", "danger")
                return redirect(request.url)
            filename = secure_filename(photo_file.filename)
            photo_path = "photos/" + filename              
            photo_file.save("static/" + photo_path) 
        else:
            photo_path = None

        # Check email
        existing = User.query.filter_by(email=email).first()
        if existing:
            flash("Email already in use!", "danger")
            return redirect(url_for('admin_add_doctors'))

        # Check License
        existing_license = Doctor.query.filter_by(license_no=license_no).first()
        if existing_license:
            flash("License number already exists!", "danger")
            return redirect(url_for('admin_add_doctors'))
        
        hashed_password = generate_password_hash(password)

        # Create user account
        user = User(
            name=name,
            email=email,
            phone=phone,
            gender=gender,
            age=age,
            password=hashed_password,
            role="doctor"
        )
        db.session.add(user)
        db.session.commit()

        # Create doctor profile
        doctor = Doctor(
            specialization=specialization,
            department_id=department_id,
            user_id=user.id,
            experience=experience,
            qualification=qualification,
            bio=bio,
            fee=fee,
            photo=photo_path,
            license_no=license_no
        )
        db.session.add(doctor)
        db.session.commit()

        flash("Doctor added successfully!", "success")
        return redirect(url_for('admin_dashboard'))

    return render_template(
        "admin/doctor_form.html",
        mode="add",
        doctor=None,
        departments=departments
    )

@app.route('/admin/doctors/edit/<int:doctor_id>', methods=['GET', 'POST'])
@login_required
def admin_edit_doctors(doctor_id):
    if current_user.role != "admin":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    doctor = Doctor.query.get_or_404(doctor_id)
    departments = Department.query.all()

    if request.method == "POST":

        # Update user profile
        doctor.user.name = request.form['name']
        doctor.user.email = request.form['email']
        doctor.user.phone = request.form['phone']
        doctor.user.gender = request.form['gender']
        doctor.user.age = request.form['age']
        new_password = request.form.get("password")
        if new_password:
            doctor.user.password = generate_password_hash(new_password)
        # Update doctor profile
        doctor.specialization = request.form['specialization']
        doctor.department_id = request.form['department_id']

        doctor.experience = request.form.get("experience")
        doctor.qualification = request.form.get("qualification")
        doctor.bio = request.form.get("bio")

        fee_raw = request.form.get("fee")
        doctor.fee = int(fee_raw) if fee_raw else None

        # Photo update only if new uploaded
        photo_file = request.files.get("photo")
        photo_path = doctor.photo  

        if photo_file and photo_file.filename != "":
            filename = secure_filename(photo_file.filename)

            #Restrict file types
            if not filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                flash("Only PNG, JPG and JPEG files are allowed!", "danger")
                return redirect(request.url)

            photo_path = "photos/" + filename 
            file_save_path = "static/" + photo_path

            photo_file.save(file_save_path)

            doctor.photo = photo_path

        db.session.commit()

        flash("Doctor updated successfully!", "success")
        return redirect(url_for('admin_dashboard'))

    return render_template(
        "admin/doctor_form.html",
        mode="edit",
        doctor=doctor,
        departments=departments
    )

@app.route('/admin/doctors/blacklist/<int:doctor_id>')
@login_required
def admin_blacklist_doctor(doctor_id):
    if current_user.role != "admin":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    doctor = Doctor.query.get_or_404(doctor_id)
    user = doctor.user

    user.is_active = False
    db.session.commit()

    flash("Doctor has been blacklisted successfully!", "warning")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/doctors/delete/<int:doctor_id>')
@login_required
def admin_delete_doctor(doctor_id):
    if current_user.role != "admin":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    doctor = Doctor.query.get_or_404(doctor_id)
    user = doctor.user

    for appt in doctor.appointment:
        if appt.treatment:
            db.session.delete(appt.treatment)

    for appt in doctor.appointment:
        db.session.delete(appt)

    db.session.delete(doctor)

    db.session.delete(user)
    db.session.commit()

    flash("Doctor permanently deleted from the system!", "success")
    return redirect(url_for('admin_dashboard'))



#Admin-Patient buttons
@app.route('/admin/patients/edit/<int:user_id>', methods=['GET', 'POST'])
@login_required
def admin_edit_patient(user_id):
    if current_user.role != "admin":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    patient = User.query.get_or_404(user_id)

    if request.method == "POST":
        patient.name = request.form['name']
        patient.email = request.form['email']
        patient.phone = request.form['phone']
        patient.gender = request.form['gender']
        patient.age = request.form['age']

        db.session.commit()
        flash("Patient updated successfully!", "success")
        return redirect(url_for('admin_dashboard'))

    return render_template("admin/patient_form.html", patient=patient)

@app.route('/admin/patients/blacklist/<int:user_id>')
@login_required
def admin_blacklist_patient(user_id):
    if current_user.role != "admin":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    patient = User.query.get_or_404(user_id)
    patient.is_active = False
    db.session.commit()

    flash("Patient has been blacklisted successfully!", "warning")
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/patients/delete/<int:user_id>')
@login_required
def admin_delete_patient(user_id):
    if current_user.role != "admin":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    patient = User.query.get_or_404(user_id)

    # Delete treatments for patient appointments
    for appt in patient.patient_appointments:
        if appt.treatment:
            db.session.delete(appt.treatment)

    # Delete appointments
    for appt in patient.patient_appointments:
        db.session.delete(appt)

    # Delete patient record
    db.session.delete(patient)
    db.session.commit()

    flash("Patient permanently deleted from the system!", "success")
    return redirect(url_for('admin_dashboard'))
    
@app.route('/admin/patient/history/<int:patient_id>')
@login_required
def admin_view_patient_history(patient_id):
    if current_user.role != "admin":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    patient = User.query.get_or_404(patient_id)

    # Only completed appointments 
    history = Appointment.query \
        .filter(
            Appointment.patient_id == patient_id,
            Appointment.status == "completed",
        ) \
        .order_by(Appointment.date.desc()) \
        .all()

    return render_template(
        "history.html",
        patient=patient,
        history=history,
        back_url=url_for('admin_dashboard')
    )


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
            Appointment.status != "cancelled",
            Appointment.status != "completed"
        )
        .order_by(Appointment.date, Appointment.slot)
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
@app.route('/doctor/profile')
@login_required
def doctor_profile():
    if current_user.role != "doctor":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    doctor = Doctor.query.filter_by(user_id=current_user.id).first()

    return render_template("doctor/profile.html", doctor=doctor)

@app.route('/doctor/treatment/<int:appointment_id>', methods=["GET", "POST"])
@login_required
def doctor_treatment_form(appointment_id):
    if current_user.role != "doctor":
        flash("Unauthorized!", "danger")
        return redirect(url_for('login'))

    appointment = Appointment.query.get_or_404(appointment_id)

    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    if appointment.doctor_id != doctor.id:
        flash("You cannot edit this appointment.", "danger")
        return redirect(url_for("doctor_dashboard"))

    treatment = appointment.treatment
    
    dept_name = appointment.doctor.department.name
    tests = DEPARTMENT_TESTS.get(dept_name, [])

    if request.method == "POST":

        visit_type = request.form.get("visit_type")

        # Multiple tests
        test_list = request.form.getlist("test_done")
        test_done = ",".join(test_list)

        # Multiple medicines
        names = request.form.getlist("med_name")
        doses = request.form.getlist("med_dose")
        med_pairs = [f"{n}:{d}" for n, d in zip(names, doses) if n]
        medicines = ",".join(med_pairs)

        diagnosis = request.form.get("diagnosis")
        prescription = request.form.get("prescription")

        if treatment:
            treatment.visit_type = visit_type
            treatment.test_done = test_done
            treatment.medicines = medicines
            treatment.diagnosis = diagnosis
            treatment.prescription = prescription
        else:
            treatment = Treatment(
                appointment_id=appointment_id,
                visit_type=visit_type,
                test_done=test_done,
                medicines=medicines,
                diagnosis=diagnosis,
                prescription=prescription
            )
            db.session.add(treatment)

        appointment.status = "completed"
        db.session.commit()
        flash("Treatment updated successfully!", "success")
        return redirect(url_for("doctor_dashboard"))

    return render_template("doctor/treatment_form.html",
                           appointment=appointment,
                           treatment=treatment,
                           tests=tests)

@app.route("/doctor/appointment/<int:appointment_id>/complete")
@login_required
def doctor_mark_complete(appointment_id):

    if current_user.role != "doctor":
        flash("Unauthorized access!", "danger")
        return redirect(url_for("login"))

    appointment = Appointment.query.get_or_404(appointment_id)

    #Doctor can update only HIS appointment
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    if appointment.doctor_id != doctor.id:
        flash("You cannot modify this appointment.", "danger")
        return redirect(url_for("doctor_dashboard"))

    appointment.status = "completed"
    db.session.commit()

    flash("Appointment marked as completed.", "success")
    return redirect(url_for("doctor_dashboard"))

@app.route("/doctor/appointment/<int:appointment_id>/cancel")
@login_required
def doctor_cancel_appointment(appointment_id):

    if current_user.role != "doctor":
        flash("Unauthorized access!", "danger")
        return redirect(url_for("login"))

    appointment = Appointment.query.get_or_404(appointment_id)

    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    if appointment.doctor_id != doctor.id:
        flash("You cannot cancel this appointment.", "danger")
        return redirect(url_for("doctor_dashboard"))

    if appointment.treatment:
        db.session.delete(appointment.treatment)

    db.session.delete(appointment)
    db.session.commit()

    flash("Appointment cancelled and removed successfully.", "success")
    return redirect(url_for("doctor_dashboard"))

@app.route('/doctor/patient/<int:patient_id>/history')
@login_required
def doctor_patient_history(patient_id):
    if current_user.role != "doctor":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    patient = User.query.get_or_404(patient_id)

    history = Appointment.query \
        .filter(
            Appointment.patient_id == patient_id,
            Appointment.status == "completed"
        ) \
        .order_by(Appointment.date.desc(), Appointment.slot.desc()) \
        .all()

    return render_template(
        "history.html",
        patient=patient,
        history=history,
        back_url=url_for('doctor_dashboard')
    )

@app.route('/doctor/availability')
@login_required
def doctor_availability():
    if current_user.role != 'doctor':
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    doctor = Doctor.query.filter_by(user_id=current_user.id).first()

    days = [(date.today() + timedelta(days=i)) for i in range(7)]

    # Fetch existing availability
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

    # Clear old availability
    DoctorAvailability.query.filter_by(doctor_id=doctor.id).delete()

    selected_slots = request.form.getlist("availability")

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
    return redirect(url_for('doctor_dashboard'))

#Patient Dash
@app.route('/patient/dashboard')
@login_required
def patient_dashboard():
    if current_user.role != "patient":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    today = date.today()

    upcoming = Appointment.query.filter(
        Appointment.patient_id == current_user.id,
        Appointment.status == "upcoming",
        Appointment.date >= today
    ).order_by(Appointment.date).all()

    departments = Department.query.all()

    return render_template(
        "patient/dashboard.html",
        patient=current_user,
        upcoming=upcoming,
        departments=departments
    )

@app.route('/patient/edit-profile', methods=['GET', 'POST'])
@login_required
def patient_edit_profile():
    if current_user.role != "patient":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    patient = current_user

    if request.method == "POST":
        patient.name = request.form["name"]
        patient.email = request.form["email"]
        patient.phone = request.form["phone"]
        patient.gender = request.form["gender"]
        patient.age = request.form["age"]

        db.session.commit()
        flash("Profile updated successfully!", "success")
        return redirect(url_for('patient_dashboard'))

    return render_template("patient/edit_profile.html", patient=patient)

@app.route('/patient/history')
@login_required
def patient_history():
    if current_user.role != "patient":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    patient = current_user

    # Only completed appointments should appear in history
    history = Appointment.query \
        .filter(
            Appointment.patient_id == patient.id,
            Appointment.status == "completed"
        ) \
        .order_by(Appointment.date.desc(), Appointment.slot.desc()) \
        .all()

    return render_template(
        "history.html",
        patient=patient,
        history=history,
        back_url=url_for('patient_dashboard')
    )

@app.route('/patient/department/<int:dept_id>')
@login_required
def patient_department(dept_id):
    if current_user.role != "patient":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    department = Department.query.get_or_404(dept_id)

    # Get doctors in this department
    doctors = Doctor.query.filter_by(department_id=dept_id).all()

    return render_template(
        "patient/department.html",
        department=department,
        doctors=doctors
    )

@app.route('/patient/doctor/<int:doctor_id>')
@login_required
def patient_view_doctor(doctor_id):
    if current_user.role != "patient":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    doctor = Doctor.query.get_or_404(doctor_id)

    return render_template(
        "patient/doctor_details.html",
        doctor=doctor
    )

@app.route('/patient/availability/<int:doctor_id>')
@login_required
def patient_availability(doctor_id):
    if current_user.role != "patient":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    doctor = Doctor.query.get_or_404(doctor_id)

    today = date.today()
    days = [today + timedelta(days=i) for i in range(7)]

    # Fetch doctor availability (doctor already selected)
    availability = DoctorAvailability.query.filter_by(doctor_id=doctor.id).all()
    doctor_slots = {(av.date, av.time_slot) for av in availability}

    # Fetch booked appointments for this doctor
    booked = Appointment.query.filter(
        Appointment.doctor_id == doctor_id,
        Appointment.status != "cancelled"
    ).all()
    booked_slots = {(appt.date, appt.slot) for appt in booked}

    return render_template(
        "patient/availability.html",
        doctor=doctor,
        days=days,
        slots=TIME_SLOTS,
        doctor_slots=doctor_slots,
        booked_slots=booked_slots
    )

@app.route('/patient/book', methods=['POST'])
@login_required
def patient_book():
    doctor_id = request.form.get("doctor_id")
    selected_slots = request.form.getlist("selected_slots[]")

    if not selected_slots:
        flash("Please select at least one slot.", "danger")
        return redirect(url_for('patient_availability', doctor_id=doctor_id))

    created_count = 0

    for item in selected_slots:
        date_str, slot = item.split("||")
        date_obj = datetime.strptime(date_str, "%Y-%m-%d").date()

        #Prevent patient from booking 2 appointments at same time
        patient_conflict = Appointment.query.filter_by(
            patient_id=current_user.id,
            date=date_obj,
            slot=slot
        ).first()
        if patient_conflict:
            continue 

        #Prevent double booking with this doctor
        doctor_conflict = Appointment.query.filter_by(
            doctor_id=doctor_id,
            date=date_obj,
            slot=slot
        ).first()
        if doctor_conflict:
            continue  # skip this slot

        #Create appointment
        appt = Appointment(
            patient_id=current_user.id,
            doctor_id=doctor_id,
            date=date_obj,
            slot=slot,
            status="upcoming"
        )
        db.session.add(appt)
        created_count += 1

    db.session.commit()

    if created_count == 0:
        flash("All selected slots were unavailable or conflicted with your schedule.", "danger")
    else:
        flash(f"{created_count} appointment(s) booked successfully!", "success")

    return redirect(url_for('patient_dashboard'))


@app.route('/patient/cancel/<int:appointment_id>')
@login_required
def patient_cancel_appointment(appointment_id):
    if current_user.role != "patient":
        flash("Unauthorized access!", "danger")
        return redirect(url_for('login'))

    appt = Appointment.query.get_or_404(appointment_id)

    if appt.patient_id != current_user.id:
        flash("You cannot cancel this appointment.", "danger")
        return redirect(url_for('patient_dashboard'))

    if appt.treatment:
        db.session.delete(appt.treatment)

    db.session.delete(appt)
    db.session.commit()

    flash("Appointment cancelled successfully!", "success")
    return redirect(url_for('patient_dashboard'))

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
    default_departments = DEPARTMENT_OVERVIEW = [
        ("Cardiology",
        "Cardiology focuses on diagnosing, treating, and preventing diseases of the heart and blood vessels. "
        "It covers conditions such as heart attacks, chest pain, heart failure, hypertension, and rhythm disorders. "
        "Cardiologists use tools like ECG, Echo, stress tests, and angiography to evaluate and manage heart health."
        ),

        ("Neurology",
        "Neurology deals with the brain, spinal cord, nerves, and muscles. It includes the management of stroke, epilepsy, "
        "migraine, neuropathies, Parkinson’s disease, memory problems, and balance disorders. Neurologists use MRI, CT scans, "
        "EEG, and nerve conduction tests to diagnose complex nervous system disorders."
        ),

        ("Orthopedics",
        "Orthopedics specializes in the musculoskeletal system—bones, joints, muscles, and the spine. It treats fractures, "
        "arthritis, sports injuries, back pain, and congenital bone problems. Orthopedic doctors use X-rays, MRI, CT scans, "
        "and physical examinations to diagnose conditions and may perform surgical or non-surgical treatments."
        ),

        ("Pediatrics",
        "Pediatrics focuses on the health of infants, children, and adolescents. It covers growth monitoring, vaccinations, "
        "nutrition guidance, developmental assessments, and treatment of childhood diseases like infections, allergies, and asthma. "
        "Pediatricians ensure overall physical, mental, and emotional development of children."
        ),

        ("Dermatology",
        "Dermatology manages conditions related to the skin, hair, and nails. This includes acne, eczema, psoriasis, fungal infections, "
        "allergic reactions, pigmentation issues, and hair fall. Dermatologists also diagnose skin cancers and provide cosmetic treatments "
        "along with medical care."
        ),

        ("General Medicine",
        "General Medicine provides primary healthcare for adults. It deals with common illnesses like fever, infections, digestive issues, "
        "thyroid disorders, diabetes, hypertension, and long-term chronic conditions. Physicians perform routine checkups, order diagnostic tests, "
        "and coordinate specialized care when needed."
        ),

        ("ENT",
        "The ENT department specializes in diseases of the ear, nose, and throat. It treats hearing loss, ear infections, sinus problems, "
        "allergies, voice disorders, tonsillitis, vertigo, and breathing issues. ENT specialists use endoscopy, audiometry, and imaging to evaluate "
        "and treat conditions affecting these areas."
        ),

        ("Urology",
        "Urology focuses on the urinary system in both males and females and the male reproductive organs. It treats kidney stones, urinary infections, "
        "prostate enlargement, infertility, bladder problems, and urinary blockages. Urologists use ultrasound, urine tests, CT scans, and cystoscopy "
        "to diagnose and treat urinary tract disorders."
        ),

        ("Gastroenterology",
        "Gastroenterology deals with the digestive system, including the esophagus, stomach, intestines, liver, gallbladder, and pancreas. "
        "It manages acidity, ulcers, liver disease, IBS, gallstones, gastritis, and pancreatitis. Gastroenterologists perform endoscopies, colonoscopies, "
        "and imaging tests to identify digestive disorders."
        ),

        ("Nephrology",
        "Nephrology specializes in kidney health and diseases. It manages chronic kidney disease, kidney infections, nephrotic syndrome, electrolyte imbalances, "
        "uncontrolled blood pressure, and dialysis care. Nephrologists perform blood and urine tests, ultrasounds, and biopsies to monitor and treat kidney function."
        ),

        ("Oncology",
        "Oncology focuses on diagnosing and treating cancer. Oncologists manage solid tumors, blood cancers, and cancer-related complications. They use biopsies, "
        "PET scans, MRIs, CT scans, and tumor marker tests to confirm diagnosis and plan treatment. Care may include chemotherapy, radiation therapy, immunotherapy, "
        "targeted therapy, and long-term follow-up."
        ),

        ("Gynecology",
        "Gynecology deals with women’s reproductive health, including menstrual issues, fertility concerns, hormonal imbalances, pregnancy-related care, infections, "
        "and menopausal health. Gynecologists perform pelvic exams, Pap smears, ultrasounds, and various diagnostic tests to treat conditions of the uterus, ovaries, "
        "and reproductive organs."
        )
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






