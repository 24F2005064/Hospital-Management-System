from flask import Flask, render_template, request, redirect,  url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user 
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db
from models import User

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
    
    doctor_count = User.query.filter_by(role="doctor").count()
    patient_count = User.query.filter_by(role="patient").count()
    appointment_count = Appointment.query.count()

    return render_template(
        "admin_dash.html",
        doctor_count = doctor_count,
        patient_count = patient_count,
        appointment_count = appointment_count
        )

#Admin buttons
@app.route('/admin/doctors')
@login_required
def admin_view_doctors():
    return "<h3>Doctor Management</h3>"

@app.route('/admin/patients')
@login_required
def admin_view_patients():
    return "<h3>Patient List</h3>"

@app.route('/admin/appointments')
@login_required
def admin_view_appointments():
    return "<h3>Appointment List</h3>"





@app.route('/doctor/dashboard')
@login_required
def doctor_dashboard():
    return "<h2>Doctor Dash</h2>"

@app.route('/patient/dashboard')
@login_required
def patient_dashboard():
    return "<h2>Patient Dash</h2>"

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Logged out successfully.", "success")
    return redirect(url_for('login'))



if __name__ == '__main__':
    with app.app_context():
        db.create_all()

    app.run(debug = True)






