"""
Task Model — OOP representation of a study task.
Includes urgency scoring for the priority-based scheduler.
"""

from datetime import datetime
from db_setup import get_connection


class Task:
    """Represents a study task with priority and deadline tracking."""

    def __init__(self, id=None, user_id=None, title=None, description=None,
                 subject=None, priority=3, deadline=None, estimated_minutes=60,
                 status='pending', urgency_score=0.0, created_at=None, updated_at=None):
        self.id = id
        self.user_id = user_id
        self.title = title
        self.description = description
        self.subject = subject
        self.priority = priority
        self.deadline = deadline
        self.estimated_minutes = estimated_minutes
        self.status = status
        self.urgency_score = urgency_score
        self.created_at = created_at
        self.updated_at = updated_at

    def calculate_urgency_score(self, priority_weight=0.4, deadline_weight=0.4, effort_weight=0.2):
        """
        Calculate urgency score using the formula:
        score = (Wp × priority) + (Wd × 1/days_left) + (We × estimated_hours)
        Higher score = more urgent.
        """
        priority_component = priority_weight * self.priority

        deadline_component = 0
        if self.deadline:
            dl = self.deadline
            if isinstance(dl, str):
                # Try multiple formats
                for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M', '%Y-%m-%d'):
                    try:
                        dl = datetime.strptime(dl, fmt)
                        break
                    except ValueError:
                        continue
            if isinstance(dl, datetime):
                days_left = (dl - datetime.now()).total_seconds() / 86400
                if days_left <= 0:
                    deadline_component = deadline_weight * 10
                else:
                    deadline_component = deadline_weight * (1.0 / max(days_left, 0.1))

        effort_hours = self.estimated_minutes / 60.0
        effort_component = effort_weight * effort_hours

        self.urgency_score = round(priority_component + deadline_component + effort_component, 4)
        return self.urgency_score

    def save(self):
        """Insert a new task into the database."""
        self.calculate_urgency_score()
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO tasks (user_id, title, description, subject, priority,
               deadline, estimated_minutes, status, urgency_score)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (self.user_id, self.title, self.description, self.subject,
             self.priority, self.deadline, self.estimated_minutes,
             self.status, self.urgency_score)
        )
        conn.commit()
        self.id = cursor.lastrowid
        conn.close()
        return self

    def update(self):
        """Update an existing task in the database."""
        self.calculate_urgency_score()
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """UPDATE tasks SET title=?, description=?, subject=?, priority=?,
               deadline=?, estimated_minutes=?, status=?, urgency_score=?
               WHERE id=? AND user_id=?""",
            (self.title, self.description, self.subject, self.priority,
             self.deadline, self.estimated_minutes, self.status,
             self.urgency_score, self.id, self.user_id)
        )
        conn.commit()
        conn.close()
        return self

    def delete(self):
        """Delete this task from the database."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE id=? AND user_id=?", (self.id, self.user_id))
        conn.commit()
        conn.close()

    def mark_completed(self):
        """Mark this task as completed."""
        self.status = 'completed'
        self.update()

    def to_dict(self):
        """Serialize task to dictionary."""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'title': self.title,
            'description': self.description,
            'subject': self.subject,
            'priority': self.priority,
            'deadline': str(self.deadline) if self.deadline else None,
            'estimated_minutes': self.estimated_minutes,
            'status': self.status,
            'urgency_score': self.urgency_score,
            'created_at': str(self.created_at) if self.created_at else None,
        }

    # ── Class Methods ────────────────────────────────────────────

    @classmethod
    def get_by_user(cls, user_id, status=None):
        """Get all tasks for a user, optionally filtered by status, sorted by urgency."""
        conn = get_connection()
        cursor = conn.cursor()
        if status:
            cursor.execute(
                "SELECT * FROM tasks WHERE user_id=? AND status=? ORDER BY urgency_score DESC",
                (user_id, status)
            )
        else:
            cursor.execute(
                "SELECT * FROM tasks WHERE user_id=? ORDER BY urgency_score DESC",
                (user_id,)
            )
        rows = cursor.fetchall()
        conn.close()
        return [cls(**dict(row)) for row in rows]

    @classmethod
    def find_by_id(cls, task_id, user_id):
        """Find a specific task by ID and user."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tasks WHERE id=? AND user_id=?", (task_id, user_id))
        row = cursor.fetchone()
        conn.close()
        if row:
            return cls(**dict(row))
        return None

    @classmethod
    def get_upcoming(cls, user_id, limit=5):
        """Get upcoming tasks sorted by deadline."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """SELECT * FROM tasks WHERE user_id=? AND status != 'completed'
               AND deadline IS NOT NULL ORDER BY deadline ASC LIMIT ?""",
            (user_id, limit)
        )
        rows = cursor.fetchall()
        conn.close()
        return [cls(**dict(row)) for row in rows]

    @classmethod
    def count_by_status(cls, user_id):
        """Count tasks grouped by status."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT status, COUNT(*) as count FROM tasks WHERE user_id=? GROUP BY status",
            (user_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        return {row['status']: row['count'] for row in rows}
