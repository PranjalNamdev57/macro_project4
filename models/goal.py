"""
Goal Model — OOP representation of a study goal.
Tracks target hours vs. current hours with progress percentage.
"""

from datetime import datetime, date
from db_setup import get_connection


class Goal:
    """Represents a study goal with hour-based tracking."""

    def __init__(self, id=None, user_id=None, title=None, description=None,
                 target_hours=10.0, current_hours=0.0, deadline=None,
                 status='active', created_at=None):
        self.id = id
        self.user_id = user_id
        self.title = title
        self.description = description
        self.target_hours = target_hours
        self.current_hours = current_hours
        self.deadline = deadline
        self.status = status
        self.created_at = created_at

    @property
    def progress_percentage(self):
        """Calculate progress as a percentage."""
        if self.target_hours <= 0:
            return 100.0
        return round(min((self.current_hours / self.target_hours) * 100, 100), 1)

    @property
    def is_expired(self):
        """Check if the goal has passed its deadline."""
        if not self.deadline:
            return False
        try:
            deadline_date = datetime.strptime(str(self.deadline), '%Y-%m-%d').date()
        except (ValueError, TypeError):
            return False
        return deadline_date < date.today()

    def save(self):
        """Insert a new goal."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO goals (user_id, title, description, target_hours,
               current_hours, deadline, status)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (self.user_id, self.title, self.description, self.target_hours,
             self.current_hours, self.deadline, self.status)
        )
        conn.commit()
        self.id = cursor.lastrowid
        conn.close()
        return self

    def update(self):
        """Update an existing goal."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """UPDATE goals SET title=?, description=?, target_hours=?,
               current_hours=?, deadline=?, status=?
               WHERE id=? AND user_id=?""",
            (self.title, self.description, self.target_hours,
             self.current_hours, self.deadline, self.status,
             self.id, self.user_id)
        )
        conn.commit()
        conn.close()
        return self

    def add_hours(self, hours):
        """Add study hours to this goal."""
        self.current_hours += hours
        if self.current_hours >= self.target_hours:
            self.status = 'completed'
        self.update()

    def delete(self):
        """Delete this goal."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM goals WHERE id=? AND user_id=?", (self.id, self.user_id))
        conn.commit()
        conn.close()

    def to_dict(self):
        """Serialize goal to dictionary."""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'title': self.title,
            'description': self.description,
            'target_hours': self.target_hours,
            'current_hours': self.current_hours,
            'progress_percentage': self.progress_percentage,
            'deadline': str(self.deadline) if self.deadline else None,
            'status': self.status,
            'created_at': str(self.created_at) if self.created_at else None,
        }

    @classmethod
    def get_by_user(cls, user_id, status=None):
        """Get all goals for a user."""
        conn = get_connection()
        cursor = conn.cursor()
        if status:
            cursor.execute(
                "SELECT * FROM goals WHERE user_id=? AND status=? ORDER BY deadline ASC",
                (user_id, status)
            )
        else:
            cursor.execute(
                "SELECT * FROM goals WHERE user_id=? ORDER BY deadline ASC", (user_id,)
            )
        rows = cursor.fetchall()
        conn.close()
        return [cls(**dict(row)) for row in rows]

    @classmethod
    def find_by_id(cls, goal_id, user_id):
        """Find a goal by ID."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM goals WHERE id=? AND user_id=?", (goal_id, user_id))
        row = cursor.fetchone()
        conn.close()
        if row:
            return cls(**dict(row))
        return None
