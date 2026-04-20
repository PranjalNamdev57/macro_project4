from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from models.course import Course

schedule_bp = Blueprint('schedule', __name__)

@schedule_bp.route('/schedule', methods=['GET'])
def view_schedule():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    user_id = session['user_id']
    username = session.get('username')
    
    # Get all courses and the structured schedule grid
    courses = Course.get_by_user(user_id)
    schedule_grid = Course.get_schedule_grid(user_id)
    
    return render_template('schedule.html', username=username, courses=courses, schedule_grid=schedule_grid)

@schedule_bp.route('/schedule/add_course', methods=['POST'])
def add_course():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    user_id = session['user_id']
    title = request.form.get('title')
    code = request.form.get('code')
    color_code = request.form.get('color_code', '#3498db')
    
    day_of_week = request.form.get('day_of_week')
    start_time = request.form.get('start_time')
    end_time = request.form.get('end_time')
    location = request.form.get('location')
    
    if not title or not day_of_week or not start_time or not end_time:
        flash("Title, Day, Start Time, and End Time are required.", 'error')
        return redirect(url_for('schedule.view_schedule'))
        
    course = Course(
        user_id=user_id,
        title=title,
        code=code,
        color_code=color_code,
        schedules=[{
            'day_of_week': day_of_week,
            'start_time': start_time,
            'end_time': end_time,
            'location': location
        }]
    )
    
    course.save()
    flash('Course added to schedule successfully!', 'success')
    return redirect(url_for('schedule.view_schedule'))

@schedule_bp.route('/schedule/delete_course/<int:course_id>', methods=['POST'])
def delete_course(course_id):
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
        
    user_id = session['user_id']
    course = Course(id=course_id, user_id=user_id)
    course.delete()
    
    flash('Course deleted from schedule.', 'success')
    return redirect(url_for('schedule.view_schedule'))
