from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os, datetime, jwt, functools

# ---------- CONFIG ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__,
            static_folder='static',
            static_url_path='/static',
            template_folder='templates')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

db = SQLAlchemy(app)

# ---------- MODELS ----------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120))
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(30), default='member')  # member/office_bearer/admin
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255))
    description = db.Column(db.Text)
    date = db.Column(db.String(80))
    venue = db.Column(db.String(255))
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    published = db.Column(db.Boolean, default=True)

class Photo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'))
    filename = db.Column(db.String(255))
    url = db.Column(db.String(512))
    uploaded_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    uploaded_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

class Publication(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255))
    authors = db.Column(db.String(255))
    link = db.Column(db.String(512))
    date = db.Column(db.String(80))

class Achievement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255))
    description = db.Column(db.Text)
    date = db.Column(db.String(80))

# ---------- HELPERS ----------
def create_token(user_id):
    payload = {
        'sub': user_id,
        'iat': datetime.datetime.utcnow(),
        'exp': datetime.datetime.utcnow() + datetime.timedelta(days=1)
    }
    return jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')

def decode_token(token):
    try:
        payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
        return payload.get('sub')
    except Exception:
        return None

def login_required(f):
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        token = request.cookies.get('token')
        uid = decode_token(token) if token else None
        user = User.query.get(uid) if uid else None
        if not user:
            return redirect(url_for('login', next=request.path))
        request.user = user
        return f(*args, **kwargs)
    return wrapper

def role_required(roles):
    def decorator(f):
        @functools.wraps(f)
        def wrapper(*args, **kwargs):
            token = request.cookies.get('token')
            uid = decode_token(token) if token else None
            user = User.query.get(uid) if uid else None
            if not user or user.role not in roles:
                flash('You do not have permission to access that page', 'danger')
                return redirect(url_for('index'))
            request.user = user
            return f(*args, **kwargs)
        return wrapper
    return decorator

# ---------- DB INIT ----------
@app.before_request
def init_db():
    if not hasattr(app, 'tables_created'):
        db.create_all()
        # create default admin if not exists
        if not User.query.filter_by(email='ieee_id@sode-edu.in').first():
            admin = User(
                name='Admin',
                email='ieee_id@sode-edu.in',
                password_hash=generate_password_hash('adminpass'),
                role='admin'
            )
            db.session.add(admin)
            db.session.commit()
        app.tables_created = True

# ---------- ROUTES ----------
import datetime  # make sure this is already imported
@app.context_processor
def inject_datetime():
    import datetime
    return dict(datetime=datetime)

@app.route('/')
def index():
    events = Event.query.filter_by(published=True).order_by(Event.created_at.desc()).limit(6).all()
    pubs = Publication.query.order_by(Publication.id.desc()).limit(6).all()
    achs = Achievement.query.order_by(Achievement.id.desc()).limit(6).all()
    return render_template(
        'index.html',
        events=events,
        pubs=pubs,
        achs=achs,
        college_name="SMVITM College IEEE",
        datetime=datetime   # pass datetime here
    )

@app.route('/about')
def about():
    return render_template('about.html', college_name="SMVITM College IEEE")

@app.route('/team')
def team():
    team = User.query.filter(User.role != 'member').all()
    return render_template('team.html', team=team, college_name="SMVITM College IEEE")

@app.route('/achievements')
def achievements():
    ach = Achievement.query.order_by(Achievement.date.desc()).all()
    return render_template('achievements.html', achievements=ach, college_name="SMVITM College IEEE")

@app.route('/publications')
def publications():
    pubs = Publication.query.order_by(Publication.date.desc()).all()
    return render_template('publications.html', publications=pubs, college_name="SMVITM College IEEE")

@app.route('/events')
def events_page():
    events = Event.query.order_by(Event.date.desc()).all()
    return render_template('events.html', events=events, college_name="SMVITM College IEEE")

# ---------- AUTH ----------
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')

        # IEEE ID validation
        if not email or not email.endswith("@sode-edu.in"):
            flash("You must register with your IEEE ID (ending with @sode-edu.in)", "danger")
            return redirect(url_for('register'))

        if not name or not password:
            flash('All fields are required', 'danger')
            return redirect(url_for('register'))

        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'danger')
            return redirect(url_for('register'))

        user = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role='member'
        )
        db.session.add(user)
        db.session.commit()
        flash('Registration successful. Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', college_name="SMVITM College IEEE")

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        email = request.form.get('email')
        password = request.form.get('password')

        # only allow IEEE emails
        if not email or not email.endswith("@sode-edu.in"):
            flash("Login only allowed with IEEE ID (ending with @sode-edu.in)", "danger")
            return redirect(url_for('login'))

        user = User.query.filter_by(email=email).first()
        if not user or not check_password_hash(user.password_hash, password):
            flash('Invalid credentials', 'danger')
            return redirect(url_for('login'))

        token = create_token(user.id)
        resp = redirect(url_for('index'))
        resp.set_cookie('token', token, httponly=True)
        return resp
    return render_template('login.html', college_name="SMVITM College IEEE")

@app.route('/logout')
def logout():
    resp = redirect(url_for('index'))
    resp.delete_cookie('token')
    flash('Logged out successfully.', 'success')
    return resp

# ---------- RUN ----------
if __name__ == '__main__':
    app.run(debug=True)
