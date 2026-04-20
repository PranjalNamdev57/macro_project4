"""
Task Routes — CRUD for study tasks + automatic rescheduling.
"""

from flask import Blueprint, request, jsonify, render_template, redirect, url_for, session
from models.task import Task
from scheduler.priority_scheduler import PriorityScheduler
from functools import wraps

task_bp = Blueprint('task_routes', __name__)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


@task_bp.route('/tasks')
@login_required
def tasks_page():
    user_id = session['user_id']
    tasks = Task.get_by_user(user_id)
    return render_template('tasks.html', tasks=tasks, username=session.get('username'))


@task_bp.route('/api/tasks', methods=['GET'])
@login_required
def get_tasks():
    user_id = session['user_id']
    status = request.args.get('status')
    tasks = Task.get_by_user(user_id, status=status)
    return jsonify([t.to_dict() for t in tasks])


@task_bp.route('/api/tasks', methods=['POST'])
@login_required
def create_task():
    user_id = session['user_id']
    data = request.get_json()

    task = Task(
        user_id=user_id,
        title=data.get('title', ''),
        description=data.get('description', ''),
        subject=data.get('subject', ''),
        priority=int(data.get('priority', 3)),
        deadline=data.get('deadline'),
        estimated_minutes=int(data.get('estimated_minutes', 60)),
        status='pending'
    )
    task.save()

    # Reschedule all tasks after adding
    scheduler = PriorityScheduler(user_id)
    scheduler.reschedule_all()

    return jsonify(task.to_dict()), 201


@task_bp.route('/api/tasks/<int:task_id>', methods=['PUT'])
@login_required
def update_task(task_id):
    user_id = session['user_id']
    task = Task.find_by_id(task_id, user_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404

    data = request.get_json()
    task.title = data.get('title', task.title)
    task.description = data.get('description', task.description)
    task.subject = data.get('subject', task.subject)
    task.priority = int(data.get('priority', task.priority))
    task.deadline = data.get('deadline', task.deadline)
    task.estimated_minutes = int(data.get('estimated_minutes', task.estimated_minutes))
    task.status = data.get('status', task.status)
    task.update()

    # Reschedule after update
    scheduler = PriorityScheduler(user_id)
    scheduler.reschedule_all()

    return jsonify(task.to_dict())


@task_bp.route('/api/tasks/<int:task_id>', methods=['DELETE'])
@login_required
def delete_task(task_id):
    user_id = session['user_id']
    task = Task.find_by_id(task_id, user_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404
    task.delete()
    return jsonify({'message': 'Task deleted'})


@task_bp.route('/api/tasks/<int:task_id>/complete', methods=['POST'])
@login_required
def complete_task(task_id):
    user_id = session['user_id']
    task = Task.find_by_id(task_id, user_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404
    task.mark_completed()
    return jsonify(task.to_dict())


@task_bp.route('/api/tasks/reschedule', methods=['POST'])
@login_required
def reschedule_tasks():
    """Manually trigger rescheduling of all tasks."""
    user_id = session['user_id']
    scheduler = PriorityScheduler(user_id)
    schedule = scheduler.get_recommended_order()
    return jsonify(schedule)
