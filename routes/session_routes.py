"""
Session Routes — Pomodoro timer and study session logging.
"""

from flask import Blueprint, request, jsonify, render_template, session
from datetime import datetime
from db_setup import get_connection
from models.progress import Progress
from functools import wraps

session_bp = Blueprint('session_routes', __name__)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Login required'}), 401
        return f(*args, **kwargs)
    return decorated


@session_bp.route('/timer')
def timer_page():
    if 'user_id' not in session:
        from flask import redirect, url_for
        return redirect(url_for('auth.login'))
    # Get user's tasks for the dropdown
    from models.task import Task
    tasks = Task.get_by_user(session['user_id'], status='pending')
    in_progress = Task.get_by_user(session['user_id'], status='in_progress')
    all_tasks = tasks + in_progress
    return render_template('timer.html', tasks=all_tasks, username=session.get('username'))


@session_bp.route('/api/sessions', methods=['POST'])
@login_required
def log_session():
    """Log a completed study session."""
    user_id = session['user_id']
    data = request.get_json()

    task_id = data.get('task_id')
    duration = int(data.get('duration_minutes', 25))
    session_type = data.get('session_type', 'pomodoro')

    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    cursor.execute(
        """INSERT INTO study_sessions (user_id, task_id, start_time, end_time,
           duration_minutes, session_type)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (user_id, task_id if task_id else None, now, now,
         duration, session_type)
    )
    conn.commit()
    session_id = cursor.lastrowid
    conn.close()

    # Update daily progress
    progress = Progress.get_today(user_id)
    progress.add_study_minutes(duration)

    # Update goal hours if task is linked to a subject
    if task_id:
        from models.task import Task
        task = Task.find_by_id(task_id, user_id)
        if task:
            from models.goal import Goal
            goals = Goal.get_by_user(user_id, status='active')
            for goal in goals:
                if goal.title and task.subject and task.subject.lower() in goal.title.lower():
                    goal.add_hours(duration / 60.0)

    return jsonify({
        'id': session_id,
        'duration_minutes': duration,
        'session_type': session_type,
        'message': f'{duration} minute session logged!'
    }), 201


@session_bp.route('/api/sessions/today', methods=['GET'])
@login_required
def get_today_sessions():
    """Get all study sessions for today."""
    user_id = session['user_id']
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """SELECT ss.*, t.title as task_title FROM study_sessions ss
           LEFT JOIN tasks t ON ss.task_id = t.id
           WHERE ss.user_id=? AND DATE(ss.start_time) = DATE('now', 'localtime')
           ORDER BY ss.start_time DESC""",
        (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()

    sessions_list = []
    for r in rows:
        row = dict(r)
        sessions_list.append({
            'id': row['id'],
            'task_title': row['task_title'] or 'Free Study',
            'duration_minutes': row['duration_minutes'],
            'session_type': row['session_type'],
            'start_time': str(row['start_time']),
        })
    return jsonify(sessions_list)
