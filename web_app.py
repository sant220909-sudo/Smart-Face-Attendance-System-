import os
import io
import time
import datetime as dt
from typing import Dict, List, Optional

from flask import Flask, render_template, request, redirect, url_for, jsonify, send_from_directory, make_response, session
from werkzeug.utils import secure_filename
import cv2
import numpy as np
from PIL import Image
import csv
from openpyxl import Workbook

# Import database components
try:
    from database import db, init_database, DatabaseManager, User, Class, Student, AttendanceRecord, FaceData
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False
    print("⚠️ MySQL components not available. Using JSON file storage.")

# Import messaging system
try:
    from messaging_system import message_system
    MESSAGING_AVAILABLE = True
except ImportError:
    MESSAGING_AVAILABLE = False
    print("⚠️ Messaging system not available.")

# Import offline SMS system
try:
    from offline_sms import offline_sms
    OFFLINE_SMS_AVAILABLE = True
except ImportError:
    OFFLINE_SMS_AVAILABLE = False
    print("⚠️ Offline SMS system not available.")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
ROSTER_DIR = os.path.join(DATA_DIR, 'rosters')
FACES_DIR = os.path.join(DATA_DIR, 'faces')
MODELS_DIR = os.path.join(BASE_DIR, 'models')
ATTENDANCE_DIR = os.path.join(BASE_DIR, 'attendance')
TEMPLATES_DIR = os.path.join(BASE_DIR, 'templates')
STATIC_DIR = os.path.join(BASE_DIR, 'static')

for d in [DATA_DIR, ROSTER_DIR, FACES_DIR, MODELS_DIR, ATTENDANCE_DIR, TEMPLATES_DIR, STATIC_DIR]:
	os.makedirs(d, exist_ok=True)

CASCADE_PATH = os.path.join(cv2.data.haarcascades, 'haarcascade_frontalface_default.xml')
FACE_CASCADE = cv2.CascadeClassifier(CASCADE_PATH)

recognizer = cv2.face.LBPHFaceRecognizer_create()

app = Flask(__name__, template_folder=TEMPLATES_DIR, static_folder=STATIC_DIR)
app.secret_key = os.environ.get('SECRET_KEY', 'change-this-in-production')
app.permanent_session_lifetime = dt.timedelta(days=30)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE=os.environ.get('SESSION_COOKIE_SAMESITE', 'Lax'),
    SESSION_COOKIE_SECURE=os.environ.get('SESSION_COOKIE_SECURE', '0') == '1',
    TEMPLATES_AUTO_RELOAD=True
)

# Initialize database if MySQL is available
if MYSQL_AVAILABLE:
    try:
        init_database(app)
        DatabaseManager.create_default_data()
        DatabaseManager.migrate_from_json()
        print("✅ MySQL database initialized successfully!")
    except Exception as e:
        print(f"⚠️ MySQL initialization failed: {e}")
        print("📝 Falling back to JSON file storage.")
        MYSQL_AVAILABLE = False

# Allowed roles for login
ALLOWED_ROLES = {"teacher", "university", "government", "admin"}

# Enhanced user store (JSON file in data/)
USERS_PATH = os.path.join(DATA_DIR, 'users.json')
USER_SESSIONS_PATH = os.path.join(DATA_DIR, 'user_sessions.json')

class UserManager:
    def __init__(self):
        self.users_path = USERS_PATH
        self.sessions_path = USER_SESSIONS_PATH
        self._ensure_users_seed()
    
    def _ensure_users_seed(self):
        """Initialize default users if database doesn't exist"""
        try:
            import json
            from werkzeug.security import generate_password_hash
            if not os.path.exists(self.users_path):
                # Enhanced default users with more information
                users = {
                    "admin": {
                        "password": generate_password_hash("admin123"),
                        "role": "admin",
                        "email": "admin@attendance.com",
                        "full_name": "System Administrator",
                        "department": "IT",
                        "created_at": dt.datetime.now().isoformat(),
                        "is_active": True,
                        "login_count": 0,
                        "last_login": None,
                        "failed_attempts": 0,
                        "locked_until": None
                    },
                    "teacher1": {
                        "password": generate_password_hash("teacher123"),
                        "role": "teacher",
                        "email": "teacher1@school.com",
                        "full_name": "John Smith",
                        "department": "Mathematics",
                        "created_at": dt.datetime.now().isoformat(),
                        "is_active": True,
                        "login_count": 0,
                        "last_login": None,
                        "failed_attempts": 0,
                        "locked_until": None
                    },
                    "university1": {
                        "password": generate_password_hash("university123"),
                        "role": "university",
                        "email": "university1@edu.com",
                        "full_name": "Dr. Sarah Johnson",
                        "department": "Academic Affairs",
                        "created_at": dt.datetime.now().isoformat(),
                        "is_active": True,
                        "login_count": 0,
                        "last_login": None,
                        "failed_attempts": 0,
                        "locked_until": None
                    },
                    "government1": {
                        "password": generate_password_hash("government123"),
                        "role": "government",
                        "email": "gov1@education.gov",
                        "full_name": "Michael Brown",
                        "department": "Education Department",
                        "created_at": dt.datetime.now().isoformat(),
                        "is_active": True,
                        "login_count": 0,
                        "last_login": None,
                        "failed_attempts": 0,
                        "locked_until": None
                    }
                }
                self._save_users(users)
                
            # Initialize sessions file
            if not os.path.exists(self.sessions_path):
                self._save_sessions({})
        except Exception as e:
            print(f"Failed to seed users: {e}")

    def _load_users(self) -> Dict:
        """Load users from JSON file"""
        try:
            import json
            with open(self.users_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Failed to load users: {e}")
            return {}

    def _save_users(self, users: Dict):
        """Save users to JSON file"""
        try:
            import json
            with open(self.users_path, 'w', encoding='utf-8') as f:
                json.dump(users, f, indent=2)
        except Exception as e:
            print(f"Failed to save users: {e}")

    def _load_sessions(self) -> Dict:
        """Load active sessions"""
        try:
            import json
            with open(self.sessions_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Failed to load sessions: {e}")
            return {}

    def _save_sessions(self, sessions: Dict):
        """Save active sessions"""
        try:
            import json
            with open(self.sessions_path, 'w', encoding='utf-8') as f:
                json.dump(sessions, f, indent=2)
        except Exception as e:
            print(f"Failed to save sessions: {e}")

    def validate_user(self, username: str, password: str, role: str) -> Dict:
        """Validate user credentials and return user data if valid"""
        from werkzeug.security import check_password_hash
        
        users = self._load_users()
        user_data = users.get(username)
        
        if not user_data:
            return {"valid": False, "error": "User not found"}
        
        if not user_data.get('is_active', True):
            return {"valid": False, "error": "Account is deactivated"}
        
        if user_data.get('role') != role:
            return {"valid": False, "error": "Invalid role"}
        
        # Check if account is locked
        locked_until = user_data.get('locked_until')
        if locked_until:
            try:
                lock_time = dt.datetime.fromisoformat(locked_until)
                if dt.datetime.now() < lock_time:
                    return {"valid": False, "error": f"Account locked until {lock_time.strftime('%Y-%m-%d %H:%M')}"}
                else:
                    # Unlock account
                    user_data['locked_until'] = None
                    user_data['failed_attempts'] = 0
                    self._save_users(users)
            except:
                user_data['locked_until'] = None
                user_data['failed_attempts'] = 0
                self._save_users(users)
        
        # Check password
        if not check_password_hash(user_data.get('password', ''), password):
            # Increment failed attempts
            user_data['failed_attempts'] = user_data.get('failed_attempts', 0) + 1
            
            # Lock account after 5 failed attempts for 30 minutes
            if user_data['failed_attempts'] >= 5:
                user_data['locked_until'] = (dt.datetime.now() + dt.timedelta(minutes=30)).isoformat()
                self._save_users(users)
                return {"valid": False, "error": "Account locked due to too many failed attempts"}
            
            self._save_users(users)
            return {"valid": False, "error": "Invalid password"}
        
        # Reset failed attempts on successful login
        user_data['failed_attempts'] = 0
        user_data['locked_until'] = None
        user_data['last_login'] = dt.datetime.now().isoformat()
        user_data['login_count'] = user_data.get('login_count', 0) + 1
        
        self._save_users(users)
        
        return {
            "valid": True,
            "user": {
                "username": username,
                "role": user_data['role'],
                "email": user_data.get('email', ''),
                "full_name": user_data.get('full_name', username),
                "department": user_data.get('department', ''),
                "last_login": user_data['last_login']
            }
        }

    def create_user(self, username: str, password: str, role: str, email: str = "", 
                   full_name: str = "", department: str = "") -> Dict:
        """Create a new user"""
        from werkzeug.security import generate_password_hash
        
        if role not in ALLOWED_ROLES:
            return {"success": False, "error": "Invalid role"}
        
        users = self._load_users()
        
        if username in users:
            return {"success": False, "error": "Username already exists"}
        
        # Validate email format if provided
        if email and '@' not in email:
            return {"success": False, "error": "Invalid email format"}
        
        # Check if email already exists
        if email:
            for user_data in users.values():
                if user_data.get('email') == email:
                    return {"success": False, "error": "Email already exists"}
        
        # Create new user
        users[username] = {
            "password": generate_password_hash(password),
            "role": role,
            "email": email,
            "full_name": full_name or username,
            "department": department,
            "created_at": dt.datetime.now().isoformat(),
            "is_active": True,
            "login_count": 0,
            "last_login": None,
            "failed_attempts": 0,
            "locked_until": None
        }
        
        self._save_users(users)
        return {"success": True, "message": "User created successfully"}

    def update_user(self, username: str, **kwargs) -> Dict:
        """Update user information"""
        users = self._load_users()
        
        if username not in users:
            return {"success": False, "error": "User not found"}
        
        # Update allowed fields
        allowed_fields = ['email', 'full_name', 'department', 'is_active']
        for field, value in kwargs.items():
            if field in allowed_fields:
                users[username][field] = value
        
        self._save_users(users)
        return {"success": True, "message": "User updated successfully"}

    def change_password(self, username: str, old_password: str, new_password: str) -> Dict:
        """Change user password"""
        from werkzeug.security import check_password_hash, generate_password_hash
        
        users = self._load_users()
        
        if username not in users:
            return {"success": False, "error": "User not found"}
        
        user_data = users[username]
        
        # Verify old password
        if not check_password_hash(user_data.get('password', ''), old_password):
            return {"success": False, "error": "Current password is incorrect"}
        
        # Update password
        user_data['password'] = generate_password_hash(new_password)
        user_data['failed_attempts'] = 0
        user_data['locked_until'] = None
        
        self._save_users(users)
        return {"success": True, "message": "Password changed successfully"}

    def get_all_users(self) -> List[Dict]:
        """Get all users (admin only)"""
        users = self._load_users()
        user_list = []
        
        for username, user_data in users.items():
            user_list.append({
                "username": username,
                "role": user_data.get('role', ''),
                "email": user_data.get('email', ''),
                "full_name": user_data.get('full_name', username),
                "department": user_data.get('department', ''),
                "is_active": user_data.get('is_active', True),
                "created_at": user_data.get('created_at', ''),
                "last_login": user_data.get('last_login', ''),
                "login_count": user_data.get('login_count', 0)
            })
        
        return user_list

# Initialize user manager
user_manager = UserManager()

# Legacy functions for backward compatibility
def _load_users():
    return user_manager._load_users()

def _save_users(users: Dict[str, Dict]):
    user_manager._save_users(users)

def _update_user_login_meta(username: str):
    # This is now handled in validate_user method
    pass

def _is_logged_in() -> bool:
    try:
        user = session.get('user')
        return bool(user) and user.get('role') in ALLOWED_ROLES
    except Exception:
        return False

def _require_login_redirect():
    if not _is_logged_in():
        return redirect(url_for('login'))
    return None

# Add CORS headers manually
@app.after_request
def after_request(response):
    # Restrict CORS to localhost by default; can be overridden via ALLOWED_ORIGINS env (comma-separated)
    allowed = os.environ.get('ALLOWED_ORIGINS')
    origins = [o.strip() for o in allowed.split(',')] if allowed else ['http://127.0.0.1:5000', 'http://localhost:5000']
    origin = request.headers.get('Origin')
    if origin and origin in origins:
        response.headers['Access-Control-Allow-Origin'] = origin
        response.headers['Vary'] = 'Origin'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
    response.headers['Access-Control-Allow-Methods'] = 'GET,PUT,POST,DELETE,OPTIONS'
    return response

# Handle preflight OPTIONS requests
@app.before_request
def handle_preflight():
    if request.method == "OPTIONS":
        response = make_response()
        allowed = os.environ.get('ALLOWED_ORIGINS')
        origins = [o.strip() for o in allowed.split(',')] if allowed else ['http://127.0.0.1:5000', 'http://localhost:5000']
        origin = request.headers.get('Origin')
        if origin and origin in origins:
            response.headers['Access-Control-Allow-Origin'] = origin
            response.headers['Vary'] = 'Origin'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
        response.headers['Access-Control-Allow-Methods'] = 'GET,PUT,POST,DELETE,OPTIONS'
        return response


def class_model_path(class_name: str) -> str:
	return os.path.join(MODELS_DIR, f'{class_name}_lbph.yml')


def load_roster(class_name: str):
    path = os.path.join(ROSTER_DIR, f'{class_name}.csv')
    if not os.path.exists(path):
        raise FileNotFoundError('Roster not found')
    rows = []
    with open(path, 'r', newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for r in reader:
            # Skip empty rows
            if not r.get('Roll') or not r.get('Name'):
                continue
            if 'Roll' in r and 'Name' in r:
                try:
                    # Preserve optional fields if present
                    student = {
                        'Roll': int(r['Roll']),
                        'Name': str(r['Name'])
                    }
                    # Include optional fields (Age, Contact, Parent_Contact) when available
                    if 'Age' in r:
                        student['Age'] = str(r.get('Age', '') or '')
                    if 'Contact' in r:
                        student['Contact'] = str(r.get('Contact', '') or '')
                    if 'Parent_Contact' in r:
                        student['Parent_Contact'] = str(r.get('Parent_Contact', '') or '')
                    rows.append(student)
                except Exception:
                    continue
    return rows


@app.route('/')
def index():
    # Redirect to login if not authenticated
    if not _is_logged_in():
        return redirect(url_for('login'))
    return render_template('dashboard.html')

@app.route('/old')
def old_index():
    classes = [f[:-4] for f in os.listdir(ROSTER_DIR) if f.lower().endswith('.csv')]
    return render_template('index.html', classes=sorted(classes))


# --- Authentication routes ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    try:
        if request.method == 'GET':
            return render_template('login.html')
        
        # POST - Enhanced login validation
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role', '').strip().lower()
        remember = request.form.get('remember')
        
        # Basic validation
        if not username or not password or not role:
            return render_template('login.html', error='All fields are required')
        
        if role not in ALLOWED_ROLES:
            return render_template('login.html', error='Invalid role selected')
        
        # Validate user credentials using enhanced user manager
        validation_result = user_manager.validate_user(username, password, role)
        
        if not validation_result['valid']:
            return render_template('login.html', error=validation_result['error'])
        
        # Success - create session
        user_data = validation_result['user']
        session['user'] = {
            'username': username,
            'role': role,
            'email': user_data.get('email', ''),
            'full_name': user_data.get('full_name', username),
            'department': user_data.get('department', ''),
            'last_login': user_data.get('last_login', '')
        }
        session.permanent = True if remember else False
        
        # Redirect based on role
        return redirect(url_for('index'))
        
    except Exception as e:
        return render_template('login.html', error=f'Login error: {str(e)}')

@app.route('/register', methods=['GET', 'POST'])
def register():
    try:
        if request.method == 'GET':
            return render_template('register.html')
        
        # POST - User registration
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        role = request.form.get('role', '').strip().lower()
        email = request.form.get('email', '').strip()
        full_name = request.form.get('full_name', '').strip()
        department = request.form.get('department', '').strip()
        
        # Validation
        if not all([username, password, role]):
            return render_template('register.html', error='Username, password, and role are required')
        
        if password != confirm_password:
            return render_template('register.html', error='Passwords do not match')
        
        if len(password) < 6:
            return render_template('register.html', error='Password must be at least 6 characters long')
        
        if role not in ALLOWED_ROLES:
            return render_template('register.html', error='Invalid role selected')
        
        # Create user
        result = user_manager.create_user(
            username=username,
            password=password,
            role=role,
            email=email,
            full_name=full_name,
            department=department
        )
        
        if result['success']:
            return render_template('login.html', success='Registration successful! Please login.')
        else:
            return render_template('register.html', error=result['error'])
            
    except Exception as e:
        return render_template('register.html', error=f'Registration error: {str(e)}')

@app.route('/change-password', methods=['GET', 'POST'])
def change_password():
    redirect_resp = _require_login_redirect()
    if redirect_resp:
        return redirect_resp
    
    try:
        if request.method == 'GET':
            return render_template('change_password.html')
        
        # POST - Change password
        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        username = session.get('user', {}).get('username')
        
        # Validation
        if not all([current_password, new_password, confirm_password]):
            return render_template('change_password.html', error='All fields are required')
        
        if new_password != confirm_password:
            return render_template('change_password.html', error='New passwords do not match')
        
        if len(new_password) < 6:
            return render_template('change_password.html', error='New password must be at least 6 characters long')
        
        # Change password
        result = user_manager.change_password(username, current_password, new_password)
        
        if result['success']:
            return render_template('change_password.html', success='Password changed successfully!')
        else:
            return render_template('change_password.html', error=result['error'])
            
    except Exception as e:
        return render_template('change_password.html', error=f'Error: {str(e)}')

@app.route('/logout')
def logout():
    try:
        session.pop('user', None)
    except Exception:
        pass
    return redirect(url_for('login'))


@app.route('/upload_roster', methods=['POST'])
def upload_roster():
	file = request.files.get('file')
	if not file:
		return redirect(url_for('index'))
	# Normalize roster filename safely
	base_name = os.path.splitext(file.filename)[0]
	safe_name = secure_filename(f"{base_name}.csv") or 'roster.csv'
	file.save(os.path.join(ROSTER_DIR, safe_name))
	return redirect(url_for('index'))


@app.route('/enroll', methods=['POST'])
def enroll():
	class_name = request.form.get('class')
	roll = request.form.get('roll')
	image = request.files.get('image')
	if not (class_name and roll and image):
		return jsonify({'ok': False, 'error': 'Missing parameters'}), 400
	try:
		roll_i = int(roll)
	except ValueError:
		return jsonify({'ok': False, 'error': 'Roll must be an integer'}), 400
	# Save one image per call; client can call multiple times
	enroll_dir = os.path.join(FACES_DIR, class_name, str(roll_i))
	os.makedirs(enroll_dir, exist_ok=True)
	img = Image.open(image.stream).convert('L')
	img_np = np.array(img)
	faces = FACE_CASCADE.detectMultiScale(img_np, scaleFactor=1.2, minNeighbors=5, minSize=(80, 80))
	if len(faces) == 0:
		# still save resized center crop to permit later training
		resized = cv2.resize(img_np, (200, 200))
		cv2.imwrite(os.path.join(enroll_dir, f'{int(time.time()*1000)}.png'), resized)
		return jsonify({'ok': True, 'faces': 0})
	x, y, w, h = faces[0]
	crop = img_np[y:y+h, x:x+w]
	crop = cv2.resize(crop, (200, 200))
	cv2.imwrite(os.path.join(enroll_dir, f'{int(time.time()*1000)}.png'), crop)
	return jsonify({'ok': True, 'faces': 1})


@app.route('/train', methods=['POST'])
def train():
	class_name = request.form.get('class')
	if not class_name:
		return jsonify({'ok': False, 'error': 'Missing class'}), 400
	faces_base = os.path.join(FACES_DIR, class_name)
	if not os.path.exists(faces_base):
		return jsonify({'ok': False, 'error': 'No faces found'}), 400
	images: List[np.ndarray] = []
	labels: List[int] = []
	for roll_dir in os.listdir(faces_base):
		roll_path = os.path.join(faces_base, roll_dir)
		if not os.path.isdir(roll_path):
			continue
		try:
			label = int(roll_dir)
		except ValueError:
			continue
		for fname in os.listdir(roll_path):
			if not fname.lower().endswith(('.png', '.jpg', '.jpeg')):
				continue
			img_path = os.path.join(roll_path, fname)
			img = Image.open(img_path).convert('L')
			img_np = np.array(img, dtype='uint8')
			images.append(img_np)
			labels.append(label)
	if not images:
		return jsonify({'ok': False, 'error': 'No images to train'}), 400
	recognizer.train(images, np.array(labels))
	recognizer.save(class_model_path(class_name))
	return jsonify({'ok': True})


@app.route('/recognize', methods=['POST'])
def recognize():
	class_name = request.form.get('class')
	image = request.files.get('image')
	if not (class_name and image):
		return jsonify({'ok': False, 'error': 'Missing parameters'}), 400
	
	model_path = class_model_path(class_name)
	if not os.path.exists(model_path):
		# Return empty results if no model is trained yet
		return jsonify({'ok': True, 'results': [], 'message': 'No model trained for this class yet'})
	
	try:
		# Load model
		recognizer.read(model_path)
		# Load roster and build valid roll set
		try:
			roster_rows = load_roster(class_name)
			valid_rolls = {int(r['Roll']) for r in roster_rows}
		except Exception:
			valid_rolls = set()
		# Prepare image and detect faces
		img = Image.open(image.stream).convert('L')
		img_np = np.array(img)
		faces = FACE_CASCADE.detectMultiScale(img_np, scaleFactor=1.2, minNeighbors=5, minSize=(100, 100))
		results = []
		# Lower confidence is better for LBPH; use threshold similar to desktop app
		CONFIDENCE_THRESHOLD = 80.0
		for (x, y, w, h) in faces:
			crop = cv2.resize(img_np[y:y+h, x:x+w], (200, 200))
			label, confidence = recognizer.predict(crop)
			# Only accept if confident and label exists in current class roster
			if (confidence < CONFIDENCE_THRESHOLD) and (int(label) in valid_rolls):
				results.append({'x': int(x), 'y': int(y), 'w': int(w), 'h': int(h), 'label': int(label), 'confidence': float(confidence)})
		return jsonify({'ok': True, 'results': results})
	except Exception as e:
		return jsonify({'ok': False, 'error': f'Recognition error: {str(e)}'}), 500


@app.route('/save_attendance', methods=['POST'])
def save_attendance():
    # Check if this is manual attendance (JSON data)
    if request.is_json:
        data = request.get_json()
        class_name = data.get('class_name')
        attendance_data = data.get('attendance_data', [])
        is_manual = data.get('manual', False)
        
        if not class_name:
            return jsonify({'success': False, 'error': 'Missing class name'}), 400
            
        roster = load_roster(class_name)
        rows = []
        now = dt.datetime.now()
        message_results = []
        
        # Process manual attendance data
        for student_data in attendance_data:
            roll = student_data.get('roll')
            name = student_data.get('name')
            status = student_data.get('status')
            time_str = student_data.get('time', now.strftime('%H:%M:%S'))
            
            if not roll or not name or not status:
                continue
                
            # Find student in roster
            student_info = None
            for student in roster:
                if student.get('Roll') == roll:
                    student_info = student
                    break
            
            if not student_info:
                continue
                
            # Create attendance record
            attendance_record = {
                'Date': now.strftime('%Y-%m-%d'),
                'Time': time_str,
                'Roll': roll,
                'Name': name,
                'Status': status,
                'Method': 'manual' if is_manual else 'automatic'
            }
            rows.append(attendance_record)
            
            # Send notification to parents (only for present students)
            if status == 'present' and (MESSAGING_AVAILABLE or OFFLINE_SMS_AVAILABLE):
                message_result = send_attendance_notification_to_parents(
                    class_name=class_name,
                    roll=roll,
                    attendance_status='present',
                    check_in_time=time_str
                )
                message_results.append({
                    'student': name,
                    'roll': roll,
                    'status': 'present',
                    'message_result': message_result
                })
        
        # Save attendance records
        if rows:
            save_attendance_to_file(class_name, rows)
            
        return jsonify({
            'success': True,
            'message': f'Attendance saved for {len(rows)} students',
            'attendance_count': len(rows),
            'message_results': message_results
        })
    
    # Original automatic attendance logic
    class_name = request.form.get('class')
    present_list = request.form.get('present', '')
    # present is comma-separated roll numbers
    if not class_name:
        return jsonify({'ok': False, 'error': 'Missing class'}), 400
    roster = load_roster(class_name)
    present = set()
    for token in present_list.split(','):
        token = token.strip()
        if not token:
            continue
        try:
            present.add(int(token))
        except ValueError:
            continue
    rows = []
    now = dt.datetime.now()
    message_results = []
    
    for r in roster:
        roll = int(r['Roll'])
        name = str(r['Name'])
        is_present = roll in present
        check_in_time = now.strftime('%H:%M:%S') if is_present else ''
        
        rows.append([roll, name, 'Yes' if is_present else 'No', check_in_time])
        
        # Send notification to parents
        if MESSAGING_AVAILABLE:
            attendance_status = 'present' if is_present else 'absent'
            message_result = send_attendance_notification_to_parents(
                class_name=class_name,
                roll=roll,
                attendance_status=attendance_status,
                check_in_time=check_in_time if is_present else None
            )
            message_results.append({
                'student': name,
                'roll': roll,
                'status': attendance_status,
                'message_result': message_result
            })
    
    date_str = dt.date.today().isoformat()
    out_path = os.path.join(ATTENDANCE_DIR, f'{date_str}_{class_name}.xlsx')
    wb = Workbook()
    ws = wb.active
    ws.title = 'Attendance'
    ws.append(['Roll', 'Name', 'Present', 'Time'])
    for row in rows:
        ws.append(row)
    wb.save(out_path)
    
    response_data = {'ok': True, 'path': out_path}
    if message_results:
        response_data['messages_sent'] = message_results
    
    return jsonify(response_data)


@app.route('/attendance/<path:filename>')
def download_attendance(filename: str):
	return send_from_directory(ATTENDANCE_DIR, filename, as_attachment=True)


# New API endpoints for the modern UI

@app.route('/api/classes')
def api_classes():
	classes = [f[:-4] for f in os.listdir(ROSTER_DIR) if f.lower().endswith('.csv')]
	return jsonify({'classes': sorted(classes)})

# Global variable to store current session attendance data
current_session_attendance = {}

@app.route('/api/dashboard-data')
def api_dashboard_data():
	try:
		# Get today's attendance data
		today = dt.date.today().isoformat()
		attendance_files = [f for f in os.listdir(ATTENDANCE_DIR) if f.startswith(today)]
		# Do not fallback to previous days; if none for today, show zero present
		
		# First, get total students from all rosters
		total_students = 0
		classes = [f[:-4] for f in os.listdir(ROSTER_DIR) if f.lower().endswith('.csv')]
		for class_name in classes:
			try:
				roster = load_roster(class_name)
				total_students += len(roster)
			except:
				continue
		
		# Track unique present students per class to avoid double counting
		present_today_set = set()  # set of tuples: (class_name, roll)
		recent_activity = []
		
		# First, add current session attendance data (unique per class + roll)
		for class_name, session_data in current_session_attendance.items():
			try:
				roster = load_roster(class_name)
				for roll in session_data['present']:
					student = next((s for s in roster if s['Roll'] == roll), None)
					if student:
						key = (class_name, int(roll))
						if key not in present_today_set:
							present_today_set.add(key)
							recent_activity.append({
								'name': student['Name'],
								'action': 'Checked in',
								'time': session_data['timestamp'][:8],  # Extract time part
								'confidence': '98.5',
								'status': 'success'
							})
			except:
				continue
		
		# Process today's attendance files (merge into the unique present set)
		if attendance_files:
			# Process all attendance files for today (in case multiple classes)
			for attendance_file in attendance_files:
				try:
					file_path = os.path.join(ATTENDANCE_DIR, attendance_file)
					from openpyxl import load_workbook
					wb = load_workbook(file_path)
					ws = wb.active
					
					# Extract class name from filename: YYYY-MM-DD_ClassName.xlsx
					class_from_file = 'Unknown'
					name_wo_ext = os.path.splitext(attendance_file)[0]
					parts = name_wo_ext.split('_', 1)
					if len(parts) == 2:
						class_from_file = parts[1]
					# Build valid roll set for this class (prevents counting unknown/removed students)
					valid_rolls_for_file = set()
					try:
						roster_for_file = load_roster(class_from_file)
						valid_rolls_for_file = {int(r['Roll']) for r in roster_for_file}
					except Exception:
						valid_rolls_for_file = set()
					
					rows = list(ws.iter_rows(values_only=True))
					if len(rows) > 1:  # Skip header
						for row in rows[1:]:
							if len(row) >= 4 and row[0] is not None:  # Ensure roll number exists
								# Handle different data types for present column
								present_value = str(row[2]).strip() if row[2] is not None else 'No'
								
								if present_value.lower() in ['yes', 'true', '1']:  # Present column
									try:
										roll_int = int(row[0])
										# Only count if this roll currently exists in that class roster
										if roll_int in valid_rolls_for_file:
											key = (class_from_file, roll_int)
											if key not in present_today_set:
												present_today_set.add(key)
												recent_activity.append({
													'name': row[1] or 'Unknown',
													'action': 'Checked in',
													'time': row[3] or 'N/A',
													'confidence': '98.5',
													'status': 'success'
												})
									except Exception:
										pass
				except Exception as e:
					print(f"Error processing attendance file {attendance_file}: {e}")
					continue
		
		# If no students found, show empty state
		if total_students == 0:
			return jsonify({
				'success': True,
				'totalStudents': 0,
				'presentToday': 0,
				'absentToday': 0,
				'attendanceRate': '0.0%',
				'recentActivity': []
			})
		
		present_today = len(present_today_set)
		absent_today = total_students - present_today
		attendance_rate = (present_today / total_students * 100) if total_students > 0 else 0
		
		# Sort recent activity by time (most recent first)
		recent_activity.sort(key=lambda x: x['time'], reverse=True)
		
		return jsonify({
			'success': True,
			'totalStudents': total_students,
			'presentToday': present_today,
			'absentToday': absent_today,
			'attendanceRate': f'{attendance_rate:.1f}%',
			'recentActivity': recent_activity[:5]  # Last 5 activities
		})
	except Exception as e:
		return jsonify({'success': False, 'error': str(e)})

@app.route('/api/class-data/<class_name>')
def api_class_data(class_name):
	try:
		roster = load_roster(class_name)
		return jsonify({'success': True, 'students': roster})
	except Exception as e:
		return jsonify({'success': False, 'error': str(e)})

@app.route('/api/students')
def api_students():
    try:
        # Get all students from all classes
        all_students = []
        classes = [f[:-4] for f in os.listdir(ROSTER_DIR) if f.lower().endswith('.csv')]
        print(f"Found classes: {classes}")
        
        for class_name in classes:
            try:
                roster = load_roster(class_name)
                print(f"Loaded {len(roster)} students from {class_name}")
                for student in roster:
                    student['class'] = class_name
                    student['id'] = student['Roll']
                    student['roll'] = student['Roll']  # Add lowercase version
                    student['name'] = student['Name']  # Add lowercase version
                    # Also add lowercase versions of optional fields to match frontend expectations
                    if 'Age' in student:
                        student['age'] = student.get('Age', '')
                    if 'Contact' in student:
                        student['contact'] = student.get('Contact', '')
                    if 'Parent_Contact' in student:
                        student['parent_contact'] = student.get('Parent_Contact', '')
                    all_students.append(student)
            except Exception as e:
                print(f"Error loading class {class_name}: {e}")
                continue
        
        print(f"Total students loaded: {len(all_students)}")
        return jsonify({'success': True, 'students': all_students})
    except Exception as e:
        print(f"Error in api_students: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/students', methods=['POST'])
def api_add_student():
	try:
		data = request.form
		class_name = data.get('class')
		roll = int(data.get('roll'))
		name = data.get('name')
		age = data.get('age')
		contact = data.get('contact')
		
		if not class_name or not roll or not name:
			return jsonify({'success': False, 'error': 'Missing required fields'})
		
		# Add to roster CSV
		roster_path = os.path.join(ROSTER_DIR, f'{class_name}.csv')
		
		# Check if file exists, if not create it
		if not os.path.exists(roster_path):
			with open(roster_path, 'w', newline='', encoding='utf-8') as f:
				writer = csv.writer(f)
				writer.writerow(['Roll', 'Name'])
		
		# Read existing data
		existing_data = []
		with open(roster_path, 'r', newline='', encoding='utf-8') as f:
			reader = csv.DictReader(f)
			existing_data = list(reader)
		
		# Check if roll already exists
		if any(int(row['Roll']) == roll for row in existing_data):
			return jsonify({'success': False, 'error': 'Roll number already exists'})
		
		# Add new student
		existing_data.append({
			'Roll': str(roll),
			'Name': name,
			'Age': age or '',
			'Contact': contact or '',
			'Parent_Contact': data.get('parent_contact', '')
		})
		
		# Write back to file
		with open(roster_path, 'w', newline='', encoding='utf-8') as f:
			fieldnames = ['Roll', 'Name', 'Age', 'Contact', 'Parent_Contact']
			writer = csv.DictWriter(f, fieldnames=fieldnames)
			writer.writeheader()
			writer.writerows(existing_data)

		# Clear any current session attendance for this class to avoid stale 'present'
		if class_name in current_session_attendance:
			try:
				del current_session_attendance[class_name]
			except Exception:
				pass
		
		return jsonify({'success': True})
	except Exception as e:
		return jsonify({'success': False, 'error': str(e)})

@app.route('/api/students/<int:roll>', methods=['PUT'])
def api_update_student(roll):
	try:
		data = request.form
		class_name = data.get('class')
		name = data.get('name')
		age = data.get('age')
		contact = data.get('contact')
		
		if not class_name:
			return jsonify({'success': False, 'error': 'Class is required'})
		
		roster_path = os.path.join(ROSTER_DIR, f'{class_name}.csv')
		if not os.path.exists(roster_path):
			return jsonify({'success': False, 'error': 'Class not found'})
		
		# Read existing data
		existing_data = []
		with open(roster_path, 'r', newline='', encoding='utf-8') as f:
			reader = csv.DictReader(f)
			existing_data = list(reader)
		
		# Find and update student
		updated = False
		for student in existing_data:
			if int(student['Roll']) == roll:
				student['Name'] = name
				student['Age'] = age or ''
				student['Contact'] = contact or ''
				student['Parent_Contact'] = data.get('parent_contact', '')
				updated = True
				break
		
		if not updated:
			return jsonify({'success': False, 'error': 'Student not found'})
		
		# Write back to file
		with open(roster_path, 'w', newline='', encoding='utf-8') as f:
			fieldnames = ['Roll', 'Name', 'Age', 'Contact', 'Parent_Contact']
			writer = csv.DictWriter(f, fieldnames=fieldnames)
			writer.writeheader()
			writer.writerows(existing_data)

		# Clear any current session attendance for this class to avoid stale 'present'
		if class_name in current_session_attendance:
			try:
				del current_session_attendance[class_name]
			except Exception:
				pass
		
		return jsonify({'success': True})
	except Exception as e:
		return jsonify({'success': False, 'error': str(e)})

@app.route('/api/update-session-attendance', methods=['POST'])
def api_update_session_attendance():
    try:
        data = request.json
        class_name = data.get('class')
        present_rolls = data.get('present', [])
        
        if not class_name:
            return jsonify({'success': False, 'error': 'Class is required'})
        
        # Normalize roll numbers to integers to match roster types
        present_ints = []
        for r in present_rolls:
            try:
                present_ints.append(int(r))
            except Exception:
                continue

        # Update current session attendance
        current_session_attendance[class_name] = {
            'present': present_ints,
            'timestamp': dt.datetime.now().isoformat()
        }
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/clear-session-attendance', methods=['POST'])
def api_clear_session_attendance():
	try:
		data = request.json
		class_name = data.get('class')
		
		if not class_name:
			return jsonify({'success': False, 'error': 'Class is required'})
		
		# Clear current session attendance for this class
		if class_name in current_session_attendance:
			del current_session_attendance[class_name]
		
		return jsonify({'success': True})
	except Exception as e:
		return jsonify({'success': False, 'error': str(e)})

@app.route('/api/students/<int:roll>', methods=['DELETE'])
def api_delete_student(roll):
	try:
		# Find student in all classes
		classes = [f[:-4] for f in os.listdir(ROSTER_DIR) if f.lower().endswith('.csv')]
		
		for class_name in classes:
			roster_path = os.path.join(ROSTER_DIR, f'{class_name}.csv')
			if not os.path.exists(roster_path):
				continue
			
			# Read existing data
			existing_data = []
			with open(roster_path, 'r', newline='', encoding='utf-8') as f:
				reader = csv.DictReader(f)
				existing_data = list(reader)
			
			# Check if student exists in this class
			student_exists = any(int(row['Roll']) == roll for row in existing_data)
			if student_exists:
				# Remove student
				existing_data = [row for row in existing_data if int(row['Roll']) != roll]
				
				# Write back to file
				with open(roster_path, 'w', newline='', encoding='utf-8') as f:
					fieldnames = ['Roll', 'Name', 'Age', 'Contact', 'Parent_Contact']
					writer = csv.DictWriter(f, fieldnames=fieldnames)
					writer.writeheader()
					writer.writerows(existing_data)
				
				# Clear any current session attendance for this class to avoid stale 'present'
				if class_name in current_session_attendance:
					try:
						del current_session_attendance[class_name]
					except Exception:
						pass
				return jsonify({'success': True})
		
		return jsonify({'success': False, 'error': 'Student not found'})
	except Exception as e:
		return jsonify({'success': False, 'error': str(e)})

@app.route('/api/reports')
def api_reports():
	try:
		period = request.args.get('period', 'this-month')
		
		# Get all attendance files (exclude report files)
		attendance_files = [f for f in os.listdir(ATTENDANCE_DIR) if f.endswith('.xlsx') and not f.startswith('attendance_report_')]
		
		# Calculate date range based on period
		if period == 'this-week':
			start_date = dt.date.today() - dt.timedelta(days=7)
		elif period == 'this-month':
			start_date = dt.date.today() - dt.timedelta(days=30)
		else:  # this-year
			start_date = dt.date.today() - dt.timedelta(days=365)
		
		# Process attendance files
		# Group daily attendance by class: {date_str: {class_name: {present, absent, total}}}
		daily_data_by_class = {}
		total_students = 0
		all_students = {}  # roll -> {'name': '', 'present_days': 0, 'total_days': 0}
		
		# Get all students from rosters
		classes = [f[:-4] for f in os.listdir(ROSTER_DIR) if f.lower().endswith('.csv')]
		for class_name in classes:
			try:
				roster = load_roster(class_name)
				for student in roster:
					roll = student['Roll']
					all_students[roll] = {
						'name': student['Name'],
						'class': class_name,
						'present_days': 0,
						'total_days': 0
					}
			except:
				continue
		
		total_students = len(all_students)
		
		# Process each attendance file
		for filename in attendance_files:
				# Extract date from filename (format: YYYY-MM-DD_ClassName.xlsx)
				date_str = filename.split('_')[0]
				file_date = dt.datetime.strptime(date_str, '%Y-%m-%d').date()
				
				if file_date >= start_date:
					file_path = os.path.join(ATTENDANCE_DIR, filename)
					from openpyxl import load_workbook
					wb = load_workbook(file_path)
					ws = wb.active
					# Extract class name from filename
					class_from_file = 'Unknown'
					name_wo_ext = os.path.splitext(filename)[0]
					parts = name_wo_ext.split('_', 1)
					if len(parts) == 2:
						class_from_file = parts[1]
					
					rows = list(ws.iter_rows(values_only=True))
					if len(rows) > 1:  # Skip header
						present_count = 0
						absent_count = 0
						
						for row in rows[1:]:
							if len(row) >= 4 and row[0] is not None:  # Ensure roll number exists
								roll = row[0]
								name = row[1] or 'Unknown'
								present = row[2] == 'Yes'
								
								if roll in all_students:
									all_students[roll]['total_days'] += 1
									if present:
										all_students[roll]['present_days'] += 1
										present_count += 1
									else:
										absent_count += 1
							
						# Only add to grouped daily data if we have actual attendance data
						if present_count > 0 or absent_count > 0:
							if date_str not in daily_data_by_class:
								daily_data_by_class[date_str] = {}
							daily_data_by_class[date_str][class_from_file] = {
								'present': present_count,
								'absent': absent_count,
								'total': present_count + absent_count
						}
		
		# Generate overview (aggregate across all classes)
		total_present = sum(cls['present'] for day in daily_data_by_class.values() for cls in day.values())
		total_absent = sum(cls['absent'] for day in daily_data_by_class.values() for cls in day.values())
		total_days = len(daily_data_by_class)
		avg_attendance = (total_present / (total_present + total_absent) * 100) if (total_present + total_absent) > 0 else 0
		
		# Count students with high attendance (>=90%) and need attention (<75%)
		high_attendance = 0
		need_attention = 0
		for student_data in all_students.values():
			if student_data['total_days'] > 0:
				rate = student_data['present_days'] / student_data['total_days']
				if rate >= 0.9:
					high_attendance += 1
				elif rate < 0.75:
					need_attention += 1
		
		overview = {
			'avgAttendance': f'{avg_attendance:.1f}%',
			'totalStudents': total_students,
			'highAttendance': high_attendance,
			'needAttention': need_attention
		}
		
		# Generate daily trends data separated by class
		daily_trends = []
		for date_str, classes_map in sorted(daily_data_by_class.items()):
			date_obj = dt.datetime.strptime(date_str, '%Y-%m-%d').date()
			formatted_date = date_obj.strftime('%a, %b %d')
			for cls_name, data in sorted(classes_map.items()):
				rate = (data['present'] / data['total'] * 100) if data['total'] > 0 else 0
				status = 'Good' if rate >= 75 else 'Poor'
				
				daily_trends.append({
					'date': formatted_date,
					'class': cls_name,
					'present': data['present'],
					'absent': data['absent'],
					'total': data['total'],
					'rate': f'{rate:.1f}%',
					'status': status
				})
		
		# Generate student report data
		student_reports = []
		for roll, student_data in all_students.items():
			if student_data['total_days'] > 0:
				rate = (student_data['present_days'] / student_data['total_days'] * 100)
				status = 'Excellent' if rate >= 90 else 'Good' if rate >= 75 else 'Poor'
				
				student_reports.append({
					'name': student_data['name'],
					'class': student_data['class'],
					'totalDays': student_data['total_days'],
					'present': student_data['present_days'],
					'absent': student_data['total_days'] - student_data['present_days'],
					'rate': f'{rate:.0f}%',
					'status': status
				})
		
		# Sort by attendance rate (descending)
		student_reports.sort(key=lambda x: float(x['rate'][:-1]), reverse=True)
		
		# No chart data returned (removed from UI)
		chart_data = []
		
		return jsonify({
			'success': True,
			'overview': overview,
			'dailyTrends': daily_trends,
			'studentReports': student_reports[:20],  # Top 20 students
			'chartData': chart_data
		})
	except Exception as e:
		return jsonify({'success': False, 'error': str(e)})

@app.route('/api/reports/download')
def api_download_report():
	try:
		period = request.args.get('period', 'this-month')
		format_type = request.args.get('format', 'excel')
		
		# Generate report filename
		date_str = dt.date.today().isoformat()
		filename = f'attendance_report_{period}_{date_str}.xlsx'
		file_path = os.path.join(ATTENDANCE_DIR, filename)
		
		# Get all attendance files
		attendance_files = [f for f in os.listdir(ATTENDANCE_DIR) if f.endswith('.xlsx') and not f.startswith('attendance_report_')]
		
		# Calculate date range based on period
		if period == 'this-week':
			start_date = dt.date.today() - dt.timedelta(days=7)
		elif period == 'this-month':
			start_date = dt.date.today() - dt.timedelta(days=30)
		else:  # this-year
			start_date = dt.date.today() - dt.timedelta(days=365)
		
		# Create comprehensive Excel report with detailed student data
		wb = Workbook()
		
		# Create Summary Sheet
		summary_ws = wb.active
		summary_ws.title = 'Summary Report'
		
		# Add summary headers
		summary_ws.append(['Date', 'Present', 'Absent', 'Total', 'Rate', 'Status'])
		
		# Process attendance files for summary
		daily_data = {}
		all_student_data = {}  # Store detailed student data
		
		for filename_att in attendance_files:
			try:
				# Extract date and class from filename (format: YYYY-MM-DD_ClassName.xlsx)
				date_str_att = filename_att.split('_')[0]
				class_name = filename_att.split('_')[1].replace('.xlsx', '') if '_' in filename_att else 'Unknown'
				file_date = dt.datetime.strptime(date_str_att, '%Y-%m-%d').date()
				
				if file_date >= start_date:
					file_path_att = os.path.join(ATTENDANCE_DIR, filename_att)
					from openpyxl import load_workbook
					wb_att = load_workbook(file_path_att)
					ws_att = wb_att.active
					
					rows = list(ws_att.iter_rows(values_only=True))
					if len(rows) > 1:  # Skip header
						present_count = 0
						absent_count = 0
						
						for row in rows[1:]:
							if len(row) >= 4:
								roll = row[0]
								name = row[1] or 'Unknown'
								present = row[2] == 'Yes'
								time = row[3] or ''
								
								# Get contact from roster
								contact = get_student_contact(class_name, roll)
								
								# Store detailed student data
								student_key = f"{class_name}_{roll}"
								if student_key not in all_student_data:
									all_student_data[student_key] = {
										'sr_no': len(all_student_data) + 1,
										'class': class_name,
										'name': name,
										'roll': roll,
										'contact': contact,
										'attendance_records': []
									}
								
								all_student_data[student_key]['attendance_records'].append({
									'date': date_str_att,
									'present': present,
									'time': time
								})
								
								if present:
									present_count += 1
								else:
									absent_count += 1
						
						# Update daily summary
						if date_str_att in daily_data:
							daily_data[date_str_att]['present'] += present_count
							daily_data[date_str_att]['absent'] += absent_count
							daily_data[date_str_att]['total'] += present_count + absent_count
						else:
							daily_data[date_str_att] = {
								'present': present_count,
								'absent': absent_count,
								'total': present_count + absent_count
							}
			except Exception as e:
				continue
		
		# Add summary data
		for date_str_att, data in sorted(daily_data.items()):
			rate = (data['present'] / data['total'] * 100) if data['total'] > 0 else 0
			status = 'Good' if rate >= 75 else 'Poor'
			summary_ws.append([date_str_att, data['present'], data['absent'], data['total'], f'{rate:.1f}%', status])
		
		# Create Detailed Student Report Sheet
		student_ws = wb.create_sheet('Student Details')
		
		# Add detailed headers
		student_ws.append(['Sr. No.', 'Class', 'Student Name', 'Roll No.', 'Contact No.', 'Total Days', 'Present Days', 'Absent Days', 'Attendance Rate', 'Status'])
		
		# Add detailed student data
		for student_key, student_data in sorted(all_student_data.items(), key=lambda x: (x[1]['class'], x[1]['roll'])):
			total_days = len(student_data['attendance_records'])
			present_days = sum(1 for record in student_data['attendance_records'] if record['present'])
			absent_days = total_days - present_days
			attendance_rate = (present_days / total_days * 100) if total_days > 0 else 0
			status = 'Excellent' if attendance_rate >= 90 else 'Good' if attendance_rate >= 75 else 'Poor'
			
			student_ws.append([
				student_data['sr_no'],
				student_data['class'],
				student_data['name'],
				student_data['roll'],
				student_data['contact'],
				total_days,
				present_days,
				absent_days,
				f'{attendance_rate:.1f}%',
				status
			])
		
		# Create Daily Attendance Sheet
		daily_ws = wb.create_sheet('Daily Attendance')
		
		# Get all unique dates and students
		all_dates = sorted(set(record['date'] for student_data in all_student_data.values() for record in student_data['attendance_records']))
		all_students = sorted(all_student_data.values(), key=lambda x: (x['class'], x['roll']))
		
		# Create headers
		headers = ['Sr. No.', 'Class', 'Student Name', 'Roll No.', 'Contact No.'] + all_dates
		daily_ws.append(headers)
		
		# Add daily attendance data
		for student_data in all_students:
			row = [
				student_data['sr_no'],
				student_data['class'],
				student_data['name'],
				student_data['roll'],
				student_data['contact']
			]
			
			# Create attendance lookup
			attendance_lookup = {record['date']: record['present'] for record in student_data['attendance_records']}
			
			# Add attendance for each date
			for date in all_dates:
				if date in attendance_lookup:
					row.append('P' if attendance_lookup[date] else 'A')
				else:
					row.append('-')
			
			daily_ws.append(row)
		
		# If no data, add a message
		if not daily_data:
			summary_ws.append(['No attendance data found for the selected period', '', '', '', '', ''])
		
		# Save the workbook
		wb.save(file_path)
		
		return send_from_directory(ATTENDANCE_DIR, filename, as_attachment=True)
	except Exception as e:
		return jsonify({'success': False, 'error': str(e)})

def get_student_contact(class_name, roll):
	"""Get student contact from roster CSV"""
	try:
		roster_path = os.path.join(ROSTER_DIR, f'{class_name}.csv')
		if os.path.exists(roster_path):
			with open(roster_path, 'r', newline='', encoding='utf-8') as f:
				reader = csv.DictReader(f)
				for row in reader:
					if int(row.get('Roll', 0)) == int(roll):
						return row.get('Contact', '')
	except Exception:
		pass
	return ''

def get_student_data(class_name, roll):
	"""Get complete student data from roster CSV"""
	try:
		roster_path = os.path.join(ROSTER_DIR, f'{class_name}.csv')
		if os.path.exists(roster_path):
			with open(roster_path, 'r', newline='', encoding='utf-8') as f:
				reader = csv.DictReader(f)
				for row in reader:
					if int(row.get('Roll', 0)) == int(roll):
						return {
							'name': row.get('Name', ''),
							'roll': int(row.get('Roll', 0)),
							'class': class_name,
							'contact': row.get('Contact', ''),
							'parent_contact': row.get('Parent_Contact', ''),
							'email': row.get('Email', ''),
							'age': row.get('Age', '')
						}
	except Exception:
		pass
	return None

def send_attendance_notification_to_parents(class_name, roll, attendance_status, check_in_time=None):
	"""Send attendance notification to parents using offline SMS system"""
	# Prioritize offline SMS system for offline operation
	if OFFLINE_SMS_AVAILABLE:
		try:
			# Get student data
			student_data = get_student_data(class_name, roll)
			if not student_data:
				return {'error': 'Student data not found'}
			
			# Send notification via offline SMS
			result = offline_sms.send_attendance_notification(
				student_data=student_data,
				attendance_status=attendance_status,
				check_in_time=check_in_time
			)
			
			# Log the result
			print(f"📱 [Offline SMS] Message sent for {student_data['name']} ({attendance_status}): {result}")
			
			return result
			
		except Exception as e:
			print(f"❌ Error sending offline SMS notification: {e}")
			# Fallback to regular messaging system if available
			pass
	
	# Fallback to regular messaging system
	if MESSAGING_AVAILABLE:
		try:
			# Get student data
			student_data = get_student_data(class_name, roll)
			if not student_data:
				return {'error': 'Student data not found'}
			
			# Send notification
			result = message_system.send_attendance_notification(
				student_data=student_data,
				attendance_status=attendance_status,
				check_in_time=check_in_time
			)
			
			# Log the result
			print(f"📱 [Regular] Message sent for {student_data['name']} ({attendance_status}): {result}")
			
			return result
			
		except Exception as e:
			print(f"❌ Error sending notification: {e}")
			return {'error': str(e)}
	
	return {'error': 'No messaging system available'}

# Messaging API endpoints
@app.route('/api/messaging/status')
def api_messaging_status():
	"""Get messaging system status"""
	status_data = {
		'regular_messaging': {
			'available': MESSAGING_AVAILABLE,
			'status': None
		},
		'offline_sms': {
			'available': OFFLINE_SMS_AVAILABLE,
			'status': None
		}
	}
	
	# Get regular messaging status
	if MESSAGING_AVAILABLE:
		try:
			status_data['regular_messaging']['status'] = message_system.get_message_status()
		except Exception as e:
			status_data['regular_messaging']['error'] = str(e)
	
	# Get offline SMS status
	if OFFLINE_SMS_AVAILABLE:
		try:
			status_data['offline_sms']['status'] = offline_sms.get_sms_status()
		except Exception as e:
			status_data['offline_sms']['error'] = str(e)
	
	return jsonify({'success': True, 'status': status_data})

@app.route('/api/messaging/test', methods=['POST'])
def api_test_messaging():
	"""Test messaging system with sample data"""
	if not MESSAGING_AVAILABLE:
		return jsonify({'error': 'Messaging system not available'})
	
	try:
		data = request.get_json()
		contact = data.get('contact', '')
		email = data.get('email', '')
		
		if not contact and not email:
			return jsonify({'error': 'Contact number or email required'})
		
		result = message_system.test_message(contact=contact, email=email)
		return jsonify({'success': True, 'result': result})
	except Exception as e:
		return jsonify({'success': False, 'error': str(e)})

@app.route('/api/messaging/send', methods=['POST'])
def api_send_message():
	"""Send custom message to parent"""
	try:
		data = request.get_json()
		class_name = data.get('class_name')
		roll = data.get('roll')
		message_type = data.get('type', 'present')  # present or absent
		
		if not all([class_name, roll]):
			return jsonify({'error': 'Class name and roll number required'})
		
		# Get student data
		student_data = get_student_data(class_name, roll)
		if not student_data:
			return jsonify({'error': 'Student not found'})
		
		# Send message using the unified function
		result = send_attendance_notification_to_parents(
			class_name=class_name,
			roll=roll,
			attendance_status=message_type,
			check_in_time=data.get('time')
		)
		
		return jsonify({'success': True, 'result': result})
	except Exception as e:
		return jsonify({'success': False, 'error': str(e)})

@app.route('/api/messaging/process-queue', methods=['POST'])
def api_process_queue():
	"""Process queued SMS messages"""
	if not OFFLINE_SMS_AVAILABLE:
		return jsonify({'error': 'Offline SMS system not available'})
	
	try:
		offline_sms.process_queued_messages()
		return jsonify({'success': True, 'message': 'Queue processed successfully'})
	except Exception as e:
		return jsonify({'success': False, 'error': str(e)})

# New page routes
@app.route('/attendance')
def attendance_page():
    redirect_resp = _require_login_redirect()
    if redirect_resp:
        return redirect_resp
    return render_template('attendance.html')

@app.route('/students')
def students_page():
    redirect_resp = _require_login_redirect()
    if redirect_resp:
        return redirect_resp
    return render_template('students.html')

@app.route('/reports')
def reports_page():
    redirect_resp = _require_login_redirect()
    if redirect_resp:
        return redirect_resp
    return render_template('reports.html')

@app.route('/messaging')
def messaging_page():
    redirect_resp = _require_login_redirect()
    if redirect_resp:
        return redirect_resp
    return render_template('messaging.html')

@app.route('/enroll')
def enroll_page():
    redirect_resp = _require_login_redirect()
    if redirect_resp:
        return redirect_resp
    return render_template('enroll.html')


# Printable manual attendance sheet
@app.route('/manual-sheet')
def manual_sheet():
    redirect_resp = _require_login_redirect()
    if redirect_resp:
        return redirect_resp
    try:
        class_name = request.args.get('class')
        date_str = request.args.get('date') or dt.date.today().isoformat()
        classes = [f[:-4] for f in os.listdir(ROSTER_DIR) if f.lower().endswith('.csv')]
        if not class_name:
            # If no class provided, show a simple selector
            return render_template('manual_sheet.html', classes=sorted(classes), class_name=None, students=[], date_str=date_str)
        try:
            roster = load_roster(class_name)
        except Exception:
            roster = []
        # Sort by roll
        roster.sort(key=lambda s: int(s.get('Roll', 0)))
        return render_template('manual_sheet.html', classes=sorted(classes), class_name=class_name, students=roster, date_str=date_str)
    except Exception as e:
        return render_template('manual_sheet.html', classes=[], class_name=None, students=[], date_str=dt.date.today().isoformat(), error=str(e))


# --- Subscription (test-only) ---
@app.route('/subscription', methods=['GET', 'POST'])
def subscription_page():
    redirect_resp = _require_login_redirect()
    if redirect_resp:
        return redirect_resp
    try:
        if request.method == 'POST':
            plan = request.form.get('plan')  # '1m' | '6m' | '12m'
            now = dt.datetime.now()
            if plan == '1m':
                expiry = now + dt.timedelta(days=30)
                price = 50
                label = '1 Month'
            elif plan == '6m':
                expiry = now + dt.timedelta(days=182)
                price = 250
                label = '6 Months'
            elif plan == '12m':
                expiry = now + dt.timedelta(days=365)
                price = 500
                label = '12 Months'
            else:
                return render_template('subscription.html', error='Invalid plan selected')
            # Store lightweight subscription marker in session (test only)
            session['subscription'] = {
                'plan': plan,
                'label': label,
                'price': price,
                'activated_at': now.isoformat(),
                'expires_at': expiry.isoformat()
            }
            session.modified = True
            return render_template('subscription.html', success=f'{label} test subscription activated.', subscription=session.get('subscription'))
        # GET
        return render_template('subscription.html', subscription=session.get('subscription'))
    except Exception as e:
        return render_template('subscription.html', error=str(e))


# --- One-page concept note (print to PDF) ---
@app.route('/one-pager')
def one_pager():
    redirect_resp = _require_login_redirect()
    if redirect_resp:
        return redirect_resp
    # Static content rendered as printable A4; user can Save as PDF
    return render_template('one_pager.html')


if __name__ == '__main__':
    host = os.environ.get('HOST', '0.0.0.0')
    try:
        port = int(os.environ.get('PORT', '5000'))
    except Exception:
        port = 5000
    debug = os.environ.get('FLASK_DEBUG', '0') == '1'
    app.run(host=host, port=port, debug=debug)