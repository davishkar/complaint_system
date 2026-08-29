from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'secret123'

# SQLite database connection
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///complaint.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# User table
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), default='user')

# Complaint table
class Complaint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    department = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(50), default='Pending')
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    user = db.relationship('User', backref='complaints')
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash("Email already exists!")
            return redirect(url_for('register'))

        new_user = User(name=name, email=email, password=password)
        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful!")
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email, password=password).first()

        if user:
            session['user_id'] = user.id
            session['role'] = user.role
            session['name'] = user.name
            session['email'] = user.email
            flash("Login successful!")

            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid email or password")

    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    complaints = Complaint.query.filter_by(user_id=session['user_id']).all()
    return render_template('dashboard.html', complaints=complaints, name=session.get('name'))

@app.route('/add_complaint', methods=['GET', 'POST'])
def add_complaint():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        department = request.form['department']

        new_complaint = Complaint(
            title=title,
            description=description,
            department=department,
            user_id=session['user_id']
        )

        db.session.add(new_complaint)
        db.session.commit()

        flash("Complaint submitted successfully!")
        return redirect(url_for('dashboard'))

    return render_template('complaint_form.html')

@app.route('/admin')
def admin_dashboard():
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))

    complaints = Complaint.query.all()
    return render_template('admin_dashboard.html', complaints=complaints, name=session.get('name'))

@app.route('/update_status/<int:id>', methods=['POST'])
def update_status(id):
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))

    complaint = Complaint.query.get_or_404(id)
    complaint.status = request.form['status']
    db.session.commit()
    flash("Complaint status updated!")
    return redirect(url_for('admin_dashboard'))

# =========================
# REPORTS ROUTE
# =========================
@app.route('/reports')
def reports():
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))

    total = Complaint.query.count()
    pending = Complaint.query.filter_by(status='Pending').count()
    progress = Complaint.query.filter_by(status='In Progress').count()
    resolved = Complaint.query.filter_by(status='Resolved').count()

    departments = db.session.query(
        Complaint.department,
        db.func.count(Complaint.id)
    ).group_by(Complaint.department).all()

    return render_template(
        'report.html',
        total=total,
        pending=pending,
        progress=progress,
        resolved=resolved,
        departments=departments
    )

@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully!")
    return redirect(url_for('login'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        print("Database tables created successfully!")
    app.run(debug=True)