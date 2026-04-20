import sqlite3
from datetime import datetime, timedelta
from db_setup import get_connection
from scheduler.priority_scheduler import PriorityScheduler
from models.task import Task
from models.user import User

# Add a test user if not exists
conn = get_connection()
c = conn.cursor()
try:
    c.execute("INSERT INTO users (username, email, password_hash) VALUES ('tester', 'test@test.com', 'hash')")
    user_id = c.lastrowid
except sqlite3.IntegrityError:
    c.execute("SELECT id FROM users WHERE username='tester'")
    user_id = c.fetchone()['id']
conn.commit()

tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S')

# Insert Tasks
c.execute("INSERT INTO tasks (user_id, title, subject, priority, deadline, status) VALUES (?, 'Math Homework', 'Math', 5, ?, 'pending')", (user_id, tomorrow))
c.execute("INSERT INTO tasks (user_id, title, subject, priority, status) VALUES (?, 'Science Project', 'Science', 3, 'pending')", (user_id,))
conn.commit()

# Test Scheduler
s = PriorityScheduler(user_id)
tasks = s.reschedule_all()
for t in tasks:
    print(f"Task: {t.title} | Priority: {t.priority} | Urgency: {t.urgency_score:.2f} | Deadline: {t.deadline}")
