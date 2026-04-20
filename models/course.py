"""
Course Model — Representation of courses and class schedules.
"""

from db_setup import get_connection

class Course:
    def __init__(self, id=None, user_id=None, title=None, code=None, color_code='#3498db', created_at=None, schedules=None):
        self.id = id
        self.user_id = user_id
        self.title = title
        self.code = code
        self.color_code = color_code
        self.created_at = created_at
        self.schedules = schedules or []

    def save(self):
        """Insert a new course into the database."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO courses (user_id, title, code, color_code) VALUES (?, ?, ?, ?)",
            (self.user_id, self.title, self.code, self.color_code)
        )
        self.id = cursor.lastrowid
        
        # Save schedules if any
        for sched in self.schedules:
            cursor.execute(
                "INSERT INTO class_schedules (course_id, day_of_week, start_time, end_time, location) VALUES (?, ?, ?, ?, ?)",
                (self.id, sched.get('day_of_week'), sched.get('start_time'), sched.get('end_time'), sched.get('location'))
            )
            
        conn.commit()
        conn.close()
        return self

    def delete(self):
        """Delete course from database."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM courses WHERE id=? AND user_id=?", (self.id, self.user_id))
        conn.commit()
        conn.close()

    @classmethod
    def get_by_user(cls, user_id):
        """Get all courses and their schedules for a user."""
        conn = get_connection()
        cursor = conn.cursor()
        
        # Get courses
        cursor.execute("SELECT * FROM courses WHERE user_id=?", (user_id,))
        course_rows = cursor.fetchall()
        
        courses = []
        for row in course_rows:
            course = cls(**dict(row))
            
            # Get schedules for this course
            cursor.execute("SELECT * FROM class_schedules WHERE course_id=?", (course.id,))
            sched_rows = cursor.fetchall()
            course.schedules = [dict(s) for s in sched_rows]
            
            courses.append(course)
            
        conn.close()
        return courses

    @classmethod
    def get_schedule_grid(cls, user_id):
        """Returns structured data suitable for building the weekly timetable grid."""
        courses = cls.get_by_user(user_id)
        
        # Group by day
        grid = {
            'Monday': [], 'Tuesday': [], 'Wednesday': [],
            'Thursday': [], 'Friday': [], 'Saturday': [], 'Sunday': []
        }
        
        for course in courses:
            for sched in course.schedules:
                day = sched.get('day_of_week')
                if day in grid:
                    grid[day].append({
                        'course_id': course.id,
                        'title': course.title,
                        'code': course.code,
                        'color_code': course.color_code,
                        'start_time': sched.get('start_time'),
                        'end_time': sched.get('end_time'),
                        'location': sched.get('location')
                    })
        
        # Sort each day's schedule by start time
        for day in grid:
            grid[day].sort(key=lambda x: x['start_time'])
            
        return grid
