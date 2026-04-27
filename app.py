from flask import Flask, render_template, request, redirect, session
import pymysql
import hashlib
import hmac
import base64

app = Flask(__name__)
app.secret_key = "your_secret_key"

# ---------------------------
# DATABASE CONNECTION
# ---------------------------
conn = pymysql.connect(
    host='localhost', 
    user='root', 
    password='', 
    db='myproject_db',  # FIXED: Changed from osa_db to myproject_db
    cursorclass=pymysql.cursors.DictCursor
)
cursor = conn.cursor()

# Django PBKDF2 password verification
def verify_django_password(password, encoded):
    """Verify Django PBKDF2 password"""
    try:
        algorithm, iterations, salt, hash_val = encoded.split('$', 3)
        if algorithm != 'pbkdf2_sha256':
            return False
        computed_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), int(iterations))
        return hmac.compare_digest(base64.b64encode(computed_hash).decode().rstrip('='), hash_val)
    except:
        return False

# ---------------------------
# LOGIN
# ---------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        # FIXED: Changed from 'users' table to 'myapp_customuser' table
        sql = "SELECT * FROM myapp_customuser WHERE username=%s"
        cursor.execute(sql, (username,))
        user = cursor.fetchone()
        # Check both plain-text (for testing) and Django hashed passwords
        if user and (password == user['password'] or verify_django_password(password, user['password'])):
            session['user_id'] = user['id']
            session['role'] = user['role']
            session['department_id'] = user['department_id']
            if user['role'] == 'superadmin':
                return redirect('/superadmin_dashboard')
            elif user['role'] == 'admin':
                return redirect('/admin_dashboard')
            else:
                return redirect('/student_dashboard')
        else:
            return "Invalid credentials"
    return render_template('login.html')

# ---------------------------
# LOGOUT
# ---------------------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# ---------------------------
# SUPERADMIN DASHBOARD
# ---------------------------
@app.route('/superadmin_dashboard')
def superadmin_dashboard():
    if 'role' in session and session['role'] == 'superadmin':
        cursor.execute("SELECT * FROM users")
        users = cursor.fetchall()
        cursor.execute("SELECT * FROM departments")
        departments = cursor.fetchall()
        cursor.execute("""
            SELECT p.*, d.name as dept_name, u.username as created_by_user
            FROM partnerships p
            JOIN departments d ON p.department_id=d.id
            JOIN users u ON p.created_by=u.id
        """)
        partnerships = cursor.fetchall()
        return render_template('superadmin_dashboard.html', users=users, departments=departments, partnerships=partnerships)
    return redirect('/login')

# ---------------------------
# ADMIN DASHBOARD
# ---------------------------
@app.route('/admin_dashboard')
def admin_dashboard():
    if 'role' in session and session['role'] == 'admin':
        dept_id = session['department_id']

        # Fetch all partnerships
        cursor.execute("""
            SELECT p.*, d.name as dept_name
            FROM partnerships p
            JOIN departments d ON p.department_id = d.id
        """)
        partnerships = cursor.fetchall()

        return render_template('admin_dashboard.html', partnerships=partnerships)
    return redirect('/login')


# ---------------------------
# STUDENT DASHBOARD
# ---------------------------
@app.route('/student_dashboard')
def student_dashboard():
    if 'role' in session and session['role'] == 'student':
        # Fetch all partnerships across all departments
        cursor.execute("""
            SELECT p.*, d.name as dept_name
            FROM partnerships p
            JOIN departments d ON p.department_id = d.id
        """)
        partnerships = cursor.fetchall()

        # Optionally, fetch departments if you want a department card view
        cursor.execute("SELECT * FROM departments")
        departments = cursor.fetchall()

        return render_template('student_dashboard.html', partnerships=partnerships, departments=departments)
    return redirect('/login')


# ---------------------------
# ADMIN CRUD FOR PARTNERSHIPS
# ---------------------------
@app.route('/add_partnership', methods=['GET', 'POST'])
def add_partnership():
    if 'role' in session and session['role'] == 'admin':
        if request.method == 'POST':
            title = request.form['title']
            description = request.form['description']
            dept_id = session['department_id']  # Admin can only add to their own department
            created_by = session['user_id']

            cursor.execute(
                "INSERT INTO partnerships (title, description, department_id, created_by) VALUES (%s, %s, %s, %s)",
                (title, description, dept_id, created_by)
            )
            conn.commit()
            return redirect('/admin_dashboard')

        return render_template('partnerships.html', action='Add')
    # Deny access for others (students, superadmins if you want)
    return redirect('/login')


@app.route('/edit_partnership/<int:id>', methods=['GET', 'POST'])
def edit_partnership(id):
    if 'role' in session and session['role'] == 'admin':
        # Check that the partnership belongs to the admin's department
        cursor.execute("SELECT * FROM partnerships WHERE id=%s AND department_id=%s", (id, session['department_id']))
        partnership = cursor.fetchone()
        if not partnership:
            return "Unauthorized action or partnership not found", 403

        if request.method == 'POST':
            title = request.form['title']
            description = request.form['description']
            cursor.execute(
                "UPDATE partnerships SET title=%s, description=%s WHERE id=%s",
                (title, description, id)
            )
            conn.commit()
            return redirect('/admin_dashboard')

        return render_template('partnerships.html', partnership=partnership, action='Edit')
    return redirect('/login')


@app.route('/delete_partnership/<int:id>')
def delete_partnership(id):
    if 'role' in session and session['role'] == 'admin':
        # Only allow delete if the partnership belongs to their department
        cursor.execute("SELECT * FROM partnerships WHERE id=%s AND department_id=%s", (id, session['department_id']))
        partnership = cursor.fetchone()
        if not partnership:
            return "Unauthorized action or partnership not found", 403

        cursor.execute("DELETE FROM partnerships WHERE id=%s", (id,))
        conn.commit()
        return redirect('/admin_dashboard')
    return redirect('/login')


# ---------------------------
# RUN APP
# ---------------------------
if __name__ == '__main__':
    app.run(debug=True, port=8000)
