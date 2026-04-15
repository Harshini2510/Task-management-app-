from flask import Flask, render_template, request, redirect, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = "secret123"

if os.environ.get('AWS_EXECUTION_ENV'):
    db_path = os.path.join('/tmp', 'task.db')
else:
    db_path = os.path.join(os.getcwd(), 'task.db')

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + db_path
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# User Table
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))

# Task Table
class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    priority = db.Column(db.String(10))
    deadline = db.Column(db.DateTime)
    status = db.Column(db.String(20), default="Pending")
    user_id = db.Column(db.Integer)

@app.route('/')
def home():
    return redirect('/login')

# Register
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        user = User(username=request.form['username'],
                    password=request.form['password'])
        db.session.add(user)
        db.session.commit()
        return redirect('/login')
    return render_template('register.html')

# Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(
            username=request.form['username'],
            password=request.form['password']
        ).first()
        if user:
            session['user_id'] = user.id
            return redirect('/dashboard')
    return render_template('login.html')

# Dashboard
@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')

    if request.method == 'POST':
        task = Task(
            title=request.form['title'],
            priority=request.form['priority'],
            deadline=datetime.strptime(request.form['deadline'], '%Y-%m-%d'),
            user_id=session['user_id']
        )
        db.session.add(task)
        db.session.commit()

    # 🔥 GET ALL TASKS (for stats)
    all_tasks = Task.query.filter_by(user_id=session['user_id']).all()

    today = datetime.today()

    # 🔴 Overdue logic
    for task in all_tasks:
        task.is_overdue = task.deadline < today and task.status != "Completed"

    # 🔥 STATS (based on all tasks)
    total = len(all_tasks)
    completed = len([t for t in all_tasks if t.status == "Completed"])
    pending = total - completed

    # 🔍 FILTER LOGIC
    filter_type = request.args.get('filter')
    tasks = all_tasks

    if filter_type == "completed":
        tasks = [t for t in all_tasks if t.status == "Completed"]
    elif filter_type == "pending":
        tasks = [t for t in all_tasks if t.status != "Completed"]
    elif filter_type == "overdue":
        tasks = [t for t in all_tasks if t.is_overdue]

    return render_template(
        'dashboard.html',
        tasks=tasks,
        total=total,
        completed=completed,
        pending=pending
    )

# Mark complete
@app.route('/complete/<int:id>')
def complete(id):
    task = Task.query.get(id)
    task.status = "Completed"
    db.session.commit()
    return redirect('/dashboard')

# Delete task
@app.route('/delete/<int:id>')
def delete(id):
    task = Task.query.get(id)
    db.session.delete(task)
    db.session.commit()
    return redirect('/dashboard')

# Logout
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect('/login')

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000)

