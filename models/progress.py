"""
Progress Model — Tracks daily study data and generates weekly summaries.
"""

import json
from datetime import datetime, date, timedelta
from db_setup import get_connection


class Progress:
    """Tracks daily study progress and produces analytical summaries."""

    def __init__(self, id=None, user_id=None, log_date=None,
                 total_study_minutes=0, tasks_completed=0,
                 goals_progress=None, created_at=None):
        self.id = id
        self.user_id = user_id
        self.log_date = log_date or str(date.today())
        self.total_study_minutes = total_study_minutes
        self.tasks_completed = tasks_completed
        # Parse goals_progress from JSON string if needed
        if isinstance(goals_progress, str):
            try:
                self.goals_progress = json.loads(goals_progress)
            except (json.JSONDecodeError, TypeError):
                self.goals_progress = {}
        else:
            self.goals_progress = goals_progress or {}
        self.created_at = created_at

    @property
    def total_study_hours(self):
        return round(self.total_study_minutes / 60.0, 2)

    def save_or_update(self):
        """Insert or update today's progress log (upsert)."""
        conn = get_connection()
        cursor = conn.cursor()
        goals_json = json.dumps(self.goals_progress) if self.goals_progress else '{}'
        cursor.execute(
            """INSERT INTO progress_logs (user_id, log_date, total_study_minutes,
               tasks_completed, goals_progress)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(user_id, log_date) DO UPDATE SET
               total_study_minutes = excluded.total_study_minutes,
               tasks_completed = excluded.tasks_completed,
               goals_progress = excluded.goals_progress""",
            (self.user_id, str(self.log_date), self.total_study_minutes,
             self.tasks_completed, goals_json)
        )
        conn.commit()
        self.id = cursor.lastrowid
        conn.close()
        return self

    def add_study_minutes(self, minutes):
        """Add minutes to today's progress."""
        self.total_study_minutes += minutes
        self.save_or_update()

    def increment_tasks_completed(self):
        """Increment the tasks completed counter."""
        self.tasks_completed += 1
        self.save_or_update()

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'log_date': str(self.log_date),
            'total_study_minutes': self.total_study_minutes,
            'total_study_hours': self.total_study_hours,
            'tasks_completed': self.tasks_completed,
            'goals_progress': self.goals_progress,
        }

    # ── Class Methods ────────────────────────────────────────────

    @classmethod
    def get_today(cls, user_id):
        """Get or create today's progress log."""
        conn = get_connection()
        cursor = conn.cursor()
        today_str = str(date.today())
        cursor.execute(
            "SELECT * FROM progress_logs WHERE user_id=? AND log_date=?",
            (user_id, today_str)
        )
        row = cursor.fetchone()
        conn.close()
        if row:
            return cls(**dict(row))
        # Create a new entry for today
        progress = cls(user_id=user_id, log_date=today_str)
        progress.save_or_update()
        return progress

    @classmethod
    def get_weekly_summary(cls, user_id):
        """Generate a weekly analytical summary (last 7 days)."""
        conn = get_connection()
        cursor = conn.cursor()
        week_ago = date.today() - timedelta(days=6)
        cursor.execute(
            """SELECT * FROM progress_logs
               WHERE user_id=? AND log_date >= ?
               ORDER BY log_date ASC""",
            (user_id, str(week_ago))
        )
        rows = cursor.fetchall()
        conn.close()

        # Build daily breakdown
        daily_data = []
        total_minutes = 0
        total_tasks = 0
        for row in rows:
            row_dict = dict(row)
            log_date_str = str(row_dict['log_date'])
            try:
                day_name = datetime.strptime(log_date_str, '%Y-%m-%d').strftime('%a')
            except ValueError:
                day_name = ''
            study_mins = row_dict['total_study_minutes'] or 0
            tasks_done = row_dict['tasks_completed'] or 0
            daily_data.append({
                'date': log_date_str,
                'day': day_name,
                'study_minutes': study_mins,
                'study_hours': round(study_mins / 60.0, 2),
                'tasks_completed': tasks_done,
            })
            total_minutes += study_mins
            total_tasks += tasks_done

        # Fill missing days with zeros
        existing_dates = {d['date'] for d in daily_data}
        for i in range(7):
            day_date = week_ago + timedelta(days=i)
            day_str = str(day_date)
            if day_str not in existing_dates:
                daily_data.append({
                    'date': day_str,
                    'day': day_date.strftime('%a'),
                    'study_minutes': 0,
                    'study_hours': 0,
                    'tasks_completed': 0,
                })
        daily_data.sort(key=lambda x: x['date'])

        return {
            'period': f"{week_ago} to {date.today()}",
            'total_study_minutes': total_minutes,
            'total_study_hours': round(total_minutes / 60.0, 2),
            'total_tasks_completed': total_tasks,
            'average_daily_minutes': round(total_minutes / 7.0, 1),
            'daily_breakdown': daily_data,
        }

    @classmethod
    def get_subject_breakdown(cls, user_id):
        """Get study time breakdown by subject for the week."""
        conn = get_connection()
        cursor = conn.cursor()
        week_ago = date.today() - timedelta(days=6)
        cursor.execute(
            """SELECT t.subject, SUM(ss.duration_minutes) as total_minutes
               FROM study_sessions ss
               LEFT JOIN tasks t ON ss.task_id = t.id
               WHERE ss.user_id=? AND ss.start_time >= ?
               GROUP BY t.subject
               ORDER BY total_minutes DESC""",
            (user_id, str(week_ago))
        )
        rows = cursor.fetchall()
        conn.close()
        return [{'subject': dict(r)['subject'] or 'General', 'minutes': dict(r)['total_minutes'] or 0} for r in rows]
