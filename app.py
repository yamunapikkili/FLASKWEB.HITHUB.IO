import os
from flask import Flask, render_template, redirect, url_for, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import InputRequired, Length, Email, EqualTo
from flask_wtf.file import FileField, FileAllowed, FileRequired

# ----------------- App Setup -----------------
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key'  # Replace with a strong secret in production
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024  # Max 2MB

# Ensure upload folder exists
if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

# ----------------- Login Manager -----------------
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# ----------------- In-Memory "Database" -----------------
users = {}  # Example: {'email@example.com': 'hashed_password'}

# ----------------- User Model -----------------
class User(UserMixin):
    def __init__(self, email):
        self.id = email
        self.email = email

# ----------------- Forms -----------------
class RegisterForm(FlaskForm):
    email = StringField('Email', validators=[InputRequired(), Email()])
    password = PasswordField('Password', validators=[InputRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[InputRequired(), EqualTo('password', message="Passwords must match")])
    submit = SubmitField('Register')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[InputRequired(), Email()])
    password = PasswordField('Password', validators=[InputRequired(), Length(min=6)])
    submit = SubmitField('Login')

class UploadForm(FlaskForm):
    image = FileField('Upload Image', validators=[
        FileRequired(),
        FileAllowed(['jpg', 'png', 'jpeg', 'gif'], 'Images only!')
    ])
    submit = SubmitField('Upload')

# ----------------- User Loader -----------------
@login_manager.user_loader
def load_user(user_id):
    if user_id in users:
        return User(user_id)
    return None

# ----------------- Routes -----------------
@app.route('/')
def home():
    return redirect(url_for('login'))

# ----- Register -----
@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data
        if email in users:
            flash('Email already registered!', 'danger')
        else:
            password_hash = generate_password_hash(form.password.data)
            users[email] = password_hash
            flash('Account created! Please log in.', 'success')
            return redirect(url_for('login'))
    return render_template('register.html', form=form)

# ----- Login -----
@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data
        password = form.password.data
        if email in users and check_password_hash(users[email], password):
            user = User(email)
            login_user(user)
            flash('Logged in successfully!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password', 'danger')
    return render_template('login.html', form=form)

# ----- Dashboard -----
@app.route('/dashboard')
@login_required
def dashboard():
    # List all uploaded images for current user
    user_files = []
    for filename in os.listdir(app.config['UPLOAD_FOLDER']):
        if filename.startswith(current_user.id + "_"):
            user_files.append(filename)
    return render_template('dashboard.html', name=current_user.email, files=user_files)

# ----- Upload Image -----
@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    form = UploadForm()
    if form.validate_on_submit():
        file = form.image.data
        filename = f"{current_user.id}_{file.filename}"  # unique filename
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        flash('Image uploaded successfully!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('upload.html', form=form)

# ----- Logout -----
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

# ----- 404 Error -----
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

# ----------------- Run App -----------------
if __name__ == '__main__':
    app.run(debug=True)
