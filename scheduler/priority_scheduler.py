"""
Priority-Based Scheduler
Implements an algorithmic scheduling system that automatically reorders
tasks based on urgency scoring when deadlines or priorities change.
"""

from datetime import datetime
from models.task import Task
from db_setup import get_connection


class PriorityScheduler:
    """
    Priority-based scheduling algorithm.

    Urgency Formula:
        score = (Wp × priority) + (Wd × 1/days_until_deadline) + (We × estimated_hours)

    When deadlines change, all user tasks are re-scored and reordered automatically.
    """

    PRIORITY_WEIGHT = 0.4
    DEADLINE_WEIGHT = 0.4
    EFFORT_WEIGHT = 0.2

    def __init__(self, user_id):
        self.user_id = user_id

    def reschedule_all(self):
        """
        Recalculate urgency scores for ALL pending/in-progress tasks
        of this user and update them in the database.
        Returns the reordered task list.
        """
        tasks = Task.get_by_user(self.user_id)
        active_tasks = [t for t in tasks if t.status in ('pending', 'in_progress')]

        # Recalculate scores
        for task in active_tasks:
            task.calculate_urgency_score(
                self.PRIORITY_WEIGHT,
                self.DEADLINE_WEIGHT,
                self.EFFORT_WEIGHT
            )

        # Batch update scores in DB
        if active_tasks:
            conn = get_connection()
            cursor = conn.cursor()
            for task in active_tasks:
                cursor.execute(
                    "UPDATE tasks SET urgency_score=? WHERE id=?",
                    (task.urgency_score, task.id)
                )
                # Auto-mark overdue tasks
                if task.deadline:
                    dl = task.deadline
                    if isinstance(dl, str):
                        for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M', '%Y-%m-%d'):
                            try:
                                dl = datetime.strptime(dl, fmt)
                                break
                            except ValueError:
                                continue
                    if isinstance(dl, datetime) and dl < datetime.now() and task.status == 'pending':
                        cursor.execute(
                            "UPDATE tasks SET status='overdue' WHERE id=?",
                            (task.id,)
                        )
                        task.status = 'overdue'
            conn.commit()
            conn.close()

        # Sort by urgency score descending
        active_tasks.sort(key=lambda t: t.urgency_score, reverse=True)
        return active_tasks

    def get_recommended_order(self):
        """
        Get the recommended study order for today.
        Returns tasks sorted by urgency with time estimates.
        """
        tasks = self.reschedule_all()
        schedule = []
        cumulative_minutes = 0

        for task in tasks:
            cumulative_minutes += task.estimated_minutes
            schedule.append({
                'task': task.to_dict(),
                'recommended_position': len(schedule) + 1,
                'cumulative_minutes': cumulative_minutes,
                'urgency_score': task.urgency_score,
            })

        return schedule

    def on_deadline_change(self, task_id, new_deadline):
        """
        Called when a task's deadline is updated.
        Updates the specific task, then reschedules all tasks.
        """
        task = Task.find_by_id(task_id, self.user_id)
        if task:
            task.deadline = new_deadline
            task.update()
        return self.reschedule_all()

    def on_priority_change(self, task_id, new_priority):
        """
        Called when a task's priority is updated.
        Updates the specific task, then reschedules all tasks.
        """
        task = Task.find_by_id(task_id, self.user_id)
        if task:
            task.priority = new_priority
            task.update()
        return self.reschedule_all()
