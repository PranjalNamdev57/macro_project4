"""
Authentication Routes — Login, Register, Logout.
"""

from flask import Blueprint, request, jsonify, render_template, redirect, url_for, session
from models.user import User

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html')

    data = request.form
    username = data.get('username', '').strip()
    password = data.get('password', '')

    if not username or not password:
        return render_template('login.html', error='Please fill in all fields.')

    user = User.find_by_username(username)
    if not user or not user.check_password(password):
        return render_template('login.html', error='Invalid username or password.')

    session['user_id'] = user.id
    session['username'] = user.username
    return redirect(url_for('task_routes.tasks_page'))


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        return render_template('register.html')

    data = request.form
    username = data.get('username', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '')
    confirm = data.get('confirm_password', '')

    if not all([username, email, password, confirm]):
        return render_template('register.html', error='Please fill in all fields.')

    if password != confirm:
        return render_template('register.html', error='Passwords do not match.')

    if len(password) < 6:
        return render_template('register.html', error='Password must be at least 6 characters.')

    if User.find_by_username(username):
        return render_template('register.html', error='Username already taken.')

    if User.find_by_email(email):
        return render_template('register.html', error='Email already registered.')

    user = User(username=username, email=email)
    user.set_password(password)
    user.save()

    session['user_id'] = user.id
    session['username'] = user.username
    return redirect(url_for('task_routes.tasks_page'))


@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))
