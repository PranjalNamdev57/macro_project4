"""
Analytics Routes — Weekly summaries and dashboard data.
"""

from flask import Blueprint, request, jsonify, render_template, session
from models.progress import Progress
from models.task import Task
from models.goal import Goal
from functools import wraps

analytics_bp = Blueprint('analytics_routes', __name__)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            from flask import redirect, url_for
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


@analytics_bp.route('/analytics')
@login_required
def analytics_page():
    user_id = session['user_id']
    summary = Progress.get_weekly_summary(user_id)
    subjects = Progress.get_subject_breakdown(user_id)
    return render_template('analytics.html',
                           summary=summary,
                           subjects=subjects,
                           username=session.get('username'))


@analytics_bp.route('/dashboard')
@login_required
def dashboard():
    user_id = session['user_id']
    tasks = Task.get_upcoming(user_id, limit=5)
    task_counts = Task.count_by_status(user_id)
    goals = Goal.get_by_user(user_id, status='active')
    today_progress = Progress.get_today(user_id)
    summary = Progress.get_weekly_summary(user_id)

    return render_template('dashboard.html',
                           tasks=tasks,
                           task_counts=task_counts,
                           goals=goals,
                           today=today_progress,
                           summary=summary,
                           username=session.get('username'))


@analytics_bp.route('/api/analytics/weekly', methods=['GET'])
@login_required
def weekly_summary():
    user_id = session['user_id']
    summary = Progress.get_weekly_summary(user_id)
    subjects = Progress.get_subject_breakdown(user_id)
    return jsonify({'summary': summary, 'subjects': subjects})


@analytics_bp.route('/api/dashboard', methods=['GET'])
@login_required
def dashboard_data():
    user_id = session['user_id']
    tasks = Task.get_upcoming(user_id, limit=5)
    task_counts = Task.count_by_status(user_id)
    goals = Goal.get_by_user(user_id, status='active')
    today = Progress.get_today(user_id)

    return jsonify({
        'upcoming_tasks': [t.to_dict() for t in tasks],
        'task_counts': task_counts,
        'active_goals': [g.to_dict() for g in goals],
        'today_progress': today.to_dict(),
    })
