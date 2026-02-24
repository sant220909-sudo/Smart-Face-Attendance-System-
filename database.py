import os
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# Database configuration
DATABASE_CONFIG = {
    'mysql': {
        'host': os.environ.get('DB_HOST', 'localhost'),
        'port': int(os.environ.get('DB_PORT', 3306)),
        'user': os.environ.get('DB_USER', 'root'),
        'password': os.environ.get('DB_PASSWORD', ''),
        'database': os.environ.get('DB_NAME', 'attendance_system'),
        'charset': 'utf8mb4'
    }
}

# SQLAlchemy instance
db = SQLAlchemy()

def get_database_url():
    """Get database URL based on configuration"""
    config = DATABASE_CONFIG['mysql']
    return f"mysql+pymysql://{config['user']}:{config['password']}@{config['host']}:{config['port']}/{config['database']}?charset={config['charset']}"

def init_database(app):
    """Initialize database with Flask app"""
    app.config['SQLALCHEMY_DATABASE_URI'] = get_database_url()
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
    }
    
    db.init_app(app)
    
    with app.app_context():
        try:
            db.create_all()
            print("✅ Database tables created successfully!")
        except Exception as e:
            print(f"❌ Database initialization error: {e}")

# Database Models
class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=True)
    full_name = db.Column(db.String(100), nullable=True)
    department = db.Column(db.String(100), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, nullable=True)
    login_count = db.Column(db.Integer, default=0)
    failed_attempts = db.Column(db.Integer, default=0)
    locked_until = db.Column(db.DateTime, nullable=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'role': self.role,
            'email': self.email,
            'full_name': self.full_name,
            'department': self.department,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'login_count': self.login_count
        }

class Class(db.Model):
    __tablename__ = 'classes'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationship
    students = db.relationship('Student', backref='class_ref', lazy=True)
    attendance_records = db.relationship('AttendanceRecord', backref='class_ref', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'is_active': self.is_active,
            'student_count': len(self.students) if self.students else 0
        }

class Student(db.Model):
    __tablename__ = 'students'
    
    id = db.Column(db.Integer, primary_key=True)
    roll_number = db.Column(db.Integer, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer, nullable=True)
    contact = db.Column(db.String(20), nullable=True)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationship
    attendance_records = db.relationship('AttendanceRecord', backref='student', lazy=True)
    
    # Unique constraint on roll_number per class
    __table_args__ = (db.UniqueConstraint('roll_number', 'class_id', name='unique_roll_per_class'),)
    
    def to_dict(self):
        return {
            'id': self.id,
            'roll_number': self.roll_number,
            'name': self.name,
            'age': self.age,
            'contact': self.contact,
            'class_id': self.class_id,
            'class_name': self.class_ref.name if self.class_ref else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'is_active': self.is_active
        }

class AttendanceRecord(db.Model):
    __tablename__ = 'attendance_records'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    is_present = db.Column(db.Boolean, default=False)
    check_in_time = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Unique constraint on student_id and date
    __table_args__ = (db.UniqueConstraint('student_id', 'date', name='unique_attendance_per_day'),)
    
    def to_dict(self):
        return {
            'id': self.id,
            'student_id': self.student_id,
            'student_name': self.student.name if self.student else None,
            'student_roll': self.student.roll_number if self.student else None,
            'class_id': self.class_id,
            'class_name': self.class_ref.name if self.class_ref else None,
            'date': self.date.isoformat() if self.date else None,
            'is_present': self.is_present,
            'check_in_time': self.check_in_time.isoformat() if self.check_in_time else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class FaceData(db.Model):
    __tablename__ = 'face_data'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    image_path = db.Column(db.String(255), nullable=False)
    face_encoding = db.Column(db.Text, nullable=True)  # Store face encoding as text
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship
    student = db.relationship('Student', backref='face_data', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'student_id': self.student_id,
            'student_name': self.student.name if self.student else None,
            'image_path': self.image_path,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

# Database utility functions
class DatabaseManager:
    @staticmethod
    def create_default_data():
        """Create default data if tables are empty"""
        try:
            # Create default admin user if no users exist
            if User.query.count() == 0:
                from werkzeug.security import generate_password_hash
                
                admin_user = User(
                    username='admin',
                    password_hash=generate_password_hash('admin123'),
                    role='admin',
                    email='admin@attendance.com',
                    full_name='System Administrator',
                    department='IT'
                )
                db.session.add(admin_user)
                
                # Create default classes
                default_classes = [
                    Class(name='ClassA', description='Primary Class A'),
                    Class(name='ClassB', description='Primary Class B'),
                    Class(name='ClassC', description='Primary Class C')
                ]
                
                for class_obj in default_classes:
                    db.session.add(class_obj)
                
                db.session.commit()
                print("✅ Default data created successfully!")
            
        except Exception as e:
            print(f"❌ Error creating default data: {e}")
            db.session.rollback()

    @staticmethod
    def migrate_from_json():
        """Migrate existing JSON data to MySQL"""
        try:
            import json
            import os
            from datetime import datetime
            
            # Migrate users
            users_file = os.path.join('data', 'users.json')
            if os.path.exists(users_file):
                with open(users_file, 'r') as f:
                    users_data = json.load(f)
                
                for username, user_data in users_data.items():
                    existing_user = User.query.filter_by(username=username).first()
                    if not existing_user:
                        user = User(
                            username=username,
                            password_hash=user_data['password'],
                            role=user_data['role'],
                            email=user_data.get('email', ''),
                            full_name=user_data.get('full_name', username),
                            department=user_data.get('department', ''),
                            is_active=user_data.get('is_active', True),
                            login_count=user_data.get('login_count', 0),
                            failed_attempts=user_data.get('failed_attempts', 0)
                        )
                        db.session.add(user)
                
                db.session.commit()
                print("✅ Users migrated successfully!")
            
            # Migrate students from CSV files
            rosters_dir = os.path.join('data', 'rosters')
            if os.path.exists(rosters_dir):
                import csv
                
                for filename in os.listdir(rosters_dir):
                    if filename.endswith('.csv'):
                        class_name = filename[:-4]  # Remove .csv extension
                        
                        # Get or create class
                        class_obj = Class.query.filter_by(name=class_name).first()
                        if not class_obj:
                            class_obj = Class(name=class_name, description=f'Class {class_name}')
                            db.session.add(class_obj)
                            db.session.flush()  # Get the ID
                        
                        # Read CSV and create students
                        csv_path = os.path.join(rosters_dir, filename)
                        with open(csv_path, 'r', encoding='utf-8') as f:
                            reader = csv.DictReader(f)
                            for row in reader:
                                if row.get('Roll') and row.get('Name'):
                                    existing_student = Student.query.filter_by(
                                        roll_number=int(row['Roll']),
                                        class_id=class_obj.id
                                    ).first()
                                    
                                    if not existing_student:
                                        student = Student(
                                            roll_number=int(row['Roll']),
                                            name=row['Name'],
                                            age=int(row['Age']) if row.get('Age') and row['Age'].isdigit() else None,
                                            contact=row.get('Contact', ''),
                                            class_id=class_obj.id
                                        )
                                        db.session.add(student)
                
                db.session.commit()
                print("✅ Students migrated successfully!")
                
        except Exception as e:
            print(f"❌ Error migrating data: {e}")
            db.session.rollback()
