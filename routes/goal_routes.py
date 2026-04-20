"""
Goal Routes — CRUD for study goals.
"""

from flask import Blueprint, request, jsonify, render_template, redirect, url_for, session
from models.goal import Goal
from functools import wraps

goal_bp = Blueprint('goal_routes', __name__)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


@goal_bp.route('/goals')
@login_required
def goals_page():
    user_id = session['user_id']
    goals = Goal.get_by_user(user_id)
    return render_template('goals.html', goals=goals, username=session.get('username'))


@goal_bp.route('/api/goals', methods=['GET'])
@login_required
def get_goals():
    user_id = session['user_id']
    goals = Goal.get_by_user(user_id)
    return jsonify([g.to_dict() for g in goals])


@goal_bp.route('/api/goals', methods=['POST'])
@login_required
def create_goal():
    user_id = session['user_id']
    data = request.get_json()

    goal = Goal(
        user_id=user_id,
        title=data.get('title', ''),
        description=data.get('description', ''),
        target_hours=float(data.get('target_hours', 10)),
        deadline=data.get('deadline'),
    )
    goal.save()
    return jsonify(goal.to_dict()), 201


@goal_bp.route('/api/goals/<int:goal_id>', methods=['PUT'])
@login_required
def update_goal(goal_id):
    user_id = session['user_id']
    goal = Goal.find_by_id(goal_id, user_id)
    if not goal:
        return jsonify({'error': 'Goal not found'}), 404

    data = request.get_json()
    goal.title = data.get('title', goal.title)
    goal.description = data.get('description', goal.description)
    goal.target_hours = float(data.get('target_hours', goal.target_hours))
    goal.current_hours = float(data.get('current_hours', goal.current_hours))
    goal.deadline = data.get('deadline', goal.deadline)
    goal.status = data.get('status', goal.status)
    goal.update()
    return jsonify(goal.to_dict())


@goal_bp.route('/api/goals/<int:goal_id>', methods=['DELETE'])
@login_required
def delete_goal(goal_id):
    user_id = session['user_id']
    goal = Goal.find_by_id(goal_id, user_id)
    if not goal:
        return jsonify({'error': 'Goal not found'}), 404
    goal.delete()
    return jsonify({'message': 'Goal deleted'})


@goal_bp.route('/api/goals/<int:goal_id>/add-hours', methods=['POST'])
@login_required
def add_hours(goal_id):
    user_id = session['user_id']
    goal = Goal.find_by_id(goal_id, user_id)
    if not goal:
        return jsonify({'error': 'Goal not found'}), 404

    data = request.get_json()
    hours = float(data.get('hours', 0))
    goal.add_hours(hours)
    return jsonify(goal.to_dict())
