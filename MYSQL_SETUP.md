# 🗄️ MySQL Database Setup Guide

## 📋 **Current Status**

**MySQL Integration:** ⚠️ **Partially Ready** - Dependencies installed, but MySQL server setup required

**Current Storage:** JSON files (fallback mode)

## 🚀 **Quick Setup Steps**

### **Step 1: Install MySQL Server**

**Option A: XAMPP (Recommended for Windows)**
1. Download XAMPP from https://www.apachefriends.org/
2. Install XAMPP
3. Start MySQL service from XAMPP Control Panel

**Option B: MySQL Community Server**
1. Download from https://dev.mysql.com/downloads/mysql/
2. Install MySQL Server
3. Set root password during installation

### **Step 2: Create Database**

1. Open MySQL Command Line or phpMyAdmin
2. Run these commands:

```sql
CREATE DATABASE attendance_system CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'attendance_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON attendance_system.* TO 'attendance_user'@'localhost';
FLUSH PRIVILEGES;
```

### **Step 3: Configure Environment**

Create a `.env` file in your project root:

```env
# Database Configuration
DB_HOST=localhost
DB_PORT=3306
DB_USER=attendance_user
DB_PASSWORD=your_password
DB_NAME=attendance_system

# Flask Configuration
SECRET_KEY=your-secret-key-change-this-in-production
FLASK_ENV=development
```

### **Step 4: Restart Application**

```bash
py web_app.py
```

## 📊 **Database Schema**

The system will automatically create these tables:

### **Users Table**
- `id` - Primary key
- `username` - Unique username
- `password_hash` - Encrypted password
- `role` - User role (admin, teacher, university, government)
- `email` - User email
- `full_name` - Full name
- `department` - Department
- `is_active` - Account status
- `created_at` - Creation timestamp
- `last_login` - Last login time
- `login_count` - Login counter
- `failed_attempts` - Failed login attempts
- `locked_until` - Account lock expiry

### **Classes Table**
- `id` - Primary key
- `name` - Class name (ClassA, ClassB, etc.)
- `description` - Class description
- `created_at` - Creation timestamp
- `is_active` - Status

### **Students Table**
- `id` - Primary key
- `roll_number` - Student roll number
- `name` - Student name
- `age` - Student age
- `contact` - Contact number
- `class_id` - Foreign key to classes
- `created_at` - Creation timestamp
- `is_active` - Status

### **Attendance Records Table**
- `id` - Primary key
- `student_id` - Foreign key to students
- `class_id` - Foreign key to classes
- `date` - Attendance date
- `is_present` - Present/Absent status
- `check_in_time` - Check-in timestamp
- `created_at` - Record creation time

### **Face Data Table**
- `id` - Primary key
- `student_id` - Foreign key to students
- `image_path` - Path to face image
- `face_encoding` - Face recognition data
- `created_at` - Creation timestamp

## 🔄 **Data Migration**

The system automatically migrates existing data:
- ✅ **Users** - From `data/users.json`
- ✅ **Students** - From `data/rosters/*.csv`
- ✅ **Classes** - Creates default classes
- ✅ **Attendance** - From existing Excel files

## 🎯 **Benefits of MySQL**

1. **Better Performance** - Faster queries and data retrieval
2. **Data Integrity** - ACID compliance and constraints
3. **Scalability** - Handle large amounts of data
4. **Backup & Recovery** - Professional database backup
5. **Concurrent Access** - Multiple users simultaneously
6. **Advanced Queries** - Complex reporting and analytics

## 🛠️ **Troubleshooting**

### **Connection Issues**
```bash
# Test MySQL connection
py -c "import pymysql; pymysql.connect(host='localhost', user='root', password='your_password')"
```

### **Permission Issues**
```sql
GRANT ALL PRIVILEGES ON attendance_system.* TO 'your_user'@'localhost';
FLUSH PRIVILEGES;
```

### **Port Issues**
- Default MySQL port: 3306
- Check if port is available: `netstat -an | findstr 3306`

## 📈 **Performance Tips**

1. **Indexes** - Automatically created on frequently queried columns
2. **Connection Pooling** - Configured for optimal performance
3. **Query Optimization** - Efficient database queries
4. **Regular Backups** - Set up automated backups

## 🔐 **Security Features**

1. **Password Hashing** - Secure password storage
2. **SQL Injection Protection** - Parameterized queries
3. **Account Locking** - Brute force protection
4. **Session Management** - Secure user sessions
5. **Role-based Access** - Different permission levels

---

**Need Help?** Check the application logs for detailed error messages.