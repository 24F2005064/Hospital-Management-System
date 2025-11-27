from flask import Flask, render_template, request, redirect,  url_for, flash
from flask_login import LoginManager, login_user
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
@app.route('/', methods=['GET','POST'])
def login():
    return render_template('login.html')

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

if __name__ == '__main__':
    with app.app_context():
        db.create_all()

    app.run(debug = True)
with app.app_context():
    user = User.query.all()
    print(user)





