#!/usr/bin/env python3
"""
MySQL Setup Script for Attendance Management System
This script helps you set up MySQL database for the attendance system.
"""

import os
import sys
import pymysql
from werkzeug.security import generate_password_hash

def create_database():
    """Create the attendance_system database"""
    try:
        # Get database configuration
        host = input("Enter MySQL host (default: localhost): ").strip() or "localhost"
        port = int(input("Enter MySQL port (default: 3306): ").strip() or "3306")
        user = input("Enter MySQL username (default: root): ").strip() or "root"
        password = input("Enter MySQL password: ").strip()
        database = input("Enter database name (default: attendance_system): ").strip() or "attendance_system"
        
        print(f"\n🔧 Connecting to MySQL server...")
        
        # Connect to MySQL server (without database)
        connection = pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            charset='utf8mb4'
        )
        
        cursor = connection.cursor()
        
        # Create database
        print(f"📊 Creating database '{database}'...")
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        connection.commit()
        
        print("✅ Database created successfully!")
        
        # Create environment file
        env_content = f"""# Database Configuration
DB_HOST={host}
DB_PORT={port}
DB_USER={user}
DB_PASSWORD={password}
DB_NAME={database}

# Flask Configuration
SECRET_KEY=your-secret-key-change-this-in-production
FLASK_ENV=development
"""
        
        with open('.env', 'w') as f:
            f.write(env_content)
        
        print("✅ Environment file (.env) created!")
        
        cursor.close()
        connection.close()
        
        print(f"\n🎉 MySQL setup completed successfully!")
        print(f"📝 Database: {database}")
        print(f"🔗 Host: {host}:{port}")
        print(f"👤 User: {user}")
        print("\n📋 Next steps:")
        print("1. Install MySQL dependencies: pip install -r requirements.txt")
        print("2. Run the web application: py web_app.py")
        print("3. The system will automatically create tables and migrate data")
        
        return True
        
    except Exception as e:
        print(f"❌ Error setting up MySQL: {e}")
        return False

def install_dependencies():
    """Install required Python packages"""
    try:
        print("📦 Installing MySQL dependencies...")
        os.system("pip install PyMySQL Flask-SQLAlchemy")
        print("✅ Dependencies installed successfully!")
        return True
    except Exception as e:
        print(f"❌ Error installing dependencies: {e}")
        return False

def main():
    print("🎓 Attendance Management System - MySQL Setup")
    print("=" * 50)
    
    # Check if MySQL is available
    try:
        import pymysql
        print("✅ PyMySQL is available")
    except ImportError:
        print("❌ PyMySQL not found. Installing...")
        if not install_dependencies():
            print("❌ Failed to install dependencies. Please install manually:")
            print("   pip install PyMySQL Flask-SQLAlchemy")
            return
    
    print("\n📋 Prerequisites:")
    print("1. MySQL server should be running")
    print("2. You should have MySQL root access or a user with CREATE DATABASE privileges")
    print("3. Make sure you have the correct MySQL credentials")
    
    proceed = input("\n🤔 Do you want to proceed with MySQL setup? (y/n): ").strip().lower()
    
    if proceed in ['y', 'yes']:
        if create_database():
            print("\n🎉 Setup completed! You can now run the web application.")
        else:
            print("\n❌ Setup failed. Please check your MySQL configuration.")
    else:
        print("\n👋 Setup cancelled. You can run this script again anytime.")

if __name__ == "__main__":
    main()
