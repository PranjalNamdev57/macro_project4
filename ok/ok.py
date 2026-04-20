import sqlite3
from datetime import datetime, timedelta

# ==========================================
# 1. DATABASE MANAGEMENT
# ==========================================
class DatabaseManager:
    """Handles all SQLite operations with encapsulation."""
    def __init__(self, db_name="student_tracker.db"):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self._setup_tables()

    def _setup_tables(self):
        """Creates the necessary schema if it doesn't exist."""
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                duration INTEGER NOT NULL,
                deadline DATETIME NOT NULL,
                priority INTEGER NOT NULL,
                status TEXT DEFAULT 'Pending',
                completed_at DATETIME
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS study_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER,
                start_time DATETIME,
                end_time DATETIME,
                FOREIGN KEY(task_id) REFERENCES tasks(id)
            )
        ''')
        self.conn.commit()

    def add_task(self, name, duration, deadline, priority):
        self.cursor.execute(
            "INSERT INTO tasks (name, duration, deadline, priority) VALUES (?, ?, ?, ?)",
            (name, duration, deadline, priority)
        )
        self.conn.commit()

    def update_deadline(self, task_id, new_deadline):
        """Triggers a need to reschedule by changing a deadline."""
        self.cursor.execute(
            "UPDATE tasks SET deadline = ? WHERE id = ?",
            (new_deadline, task_id)
        )
        self.conn.commit()

    def mark_completed(self, task_id):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.cursor.execute(
            "UPDATE tasks SET status = 'Completed', completed_at = ? WHERE id = ?",
            (now, task_id)
        )
        self.conn.commit()

    def get_pending_tasks(self):
        self.cursor.execute("SELECT * FROM tasks WHERE status = 'Pending'")
        return self.cursor.fetchall()


# ==========================================
# 2. ALGORITHMIC SCHEDULER
# ==========================================
class Scheduler:
    """Implements Priority-Based Interval Scheduling."""
    def __init__(self, db_manager):
        self.db = db_manager

    def generate_schedule(self, start_date):
        """
        Greedy interval scheduling based on Earliest Deadline First (EDF)
        and Priority weighting. Automatically called when deadlines change.
        """
        # Clear future sessions to reorganize
        self.db.cursor.execute("DELETE FROM study_sessions")
        self.db.conn.commit()

        pending_tasks = self.db.get_pending_tasks()
        if not pending_tasks:
            return []

        # Algorithm Step 1: Sort by Deadline (Ascending), then Priority (Ascending, 1 is highest)
        # Task tuple: (id, name, duration, deadline, priority, status, completed_at)
        sorted_tasks = sorted(
            pending_tasks, 
            key=lambda x: (datetime.strptime(x[3], "%Y-%m-%d %H:%M:%S"), x[4])
        )

        # Algorithm Step 2: Assign non-overlapping intervals
        current_time = start_date
        schedule = []

        for task in sorted_tasks:
            task_id, name, duration = task[0], task[1], task[2]
            
            # Assume we only study between 9 AM and 5 PM
            if current_time.hour >= 17:
                current_time = current_time.replace(hour=9, minute=0) + timedelta(days=1)

            end_time = current_time + timedelta(hours=duration)
            
            # Save the allocated interval to the database
            self.db.cursor.execute(
                "INSERT INTO study_sessions (task_id, start_time, end_time) VALUES (?, ?, ?)",
                (task_id, current_time.strftime("%Y-%m-%d %H:%M:%S"), end_time.strftime("%Y-%m-%d %H:%M:%S"))
            )
            
            schedule.append((name, current_time, end_time))
            current_time = end_time  # Move the timeline forward

        self.db.conn.commit()
        return schedule


# ==========================================
# 3. ANALYTICS ENGINE
# ==========================================
class AnalyticsEngine:
    """Generates weekly progress reports based on database records."""
    def __init__(self, db_manager):
        self.db = db_manager

    def generate_weekly_summary(self):
        """Calculates metrics for tasks completed in the last 7 days."""
        seven_days_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
        
        self.db.cursor.execute('''
            SELECT duration, priority FROM tasks 
            WHERE status = 'Completed' AND completed_at >= ?
        ''', (seven_days_ago,))
        
        recent_completed = self.db.cursor.fetchall()
        
        total_hours = sum(task[0] for task in recent_completed)
        high_priority_hours = sum(task[0] for task in recent_completed if task[1] == 1)
        
        print("\n" + "="*40)
        print("📊 WEEKLY PRODUCTIVITY ANALYTICS")
        print("="*40)
        print(f"Tasks Completed This Week: {len(recent_completed)}")
        print(f"Total Hours Studied:       {total_hours} hrs")
        if total_hours > 0:
            focus = (high_priority_hours / total_hours) * 100
            print(f"High-Priority Focus Rate:  {focus:.1f}%")
        print("="*40)


# ==========================================
# 4. MAIN APPLICATION CLI
# ==========================================
class StudentApp:
    def __init__(self):
        self.db = DatabaseManager()
        self.scheduler = Scheduler(self.db)
        self.analytics = AnalyticsEngine(self.db)

    def run(self):
        print("\n🎓 Welcome to the OOP Intelligent Study Planner")
        while True:
            print("\n1. Add New Task/Goal")
            print("2. Change a Deadline (Triggers Re-Scheduling)")
            print("3. View Current Optimized Schedule")
            print("4. Mark Task as Completed")
            print("5. Generate Weekly Analytics")
            print("6. Exit")
            
            choice = input("Select an option: ")

            if choice == '1':
                name = input("Task Name: ")
                duration = int(input("Duration (hours): "))
                deadline = input("Deadline (YYYY-MM-DD HH:MM:SS): ")
                priority = int(input("Priority (1=High, 2=Med, 3=Low): "))
                self.db.add_task(name, duration, deadline, priority)
                print("[Success] Task Added!")

            elif choice == '2':
                task_id = int(input("Enter Task ID to modify: "))
                new_date = input("Enter New Deadline (YYYY-MM-DD HH:MM:SS): ")
                self.db.update_deadline(task_id, new_date)
                print("[Success] Deadline updated. The system will reorganize tasks automatically upon next schedule view.")

            elif choice == '3':
                print("\n🗓️ Generating Optimized Schedule...")
                # Algorithm automatically runs based on current DB state
                schedule = self.scheduler.generate_schedule(datetime.now().replace(hour=9, minute=0, second=0))
                for item in schedule:
                    print(f"Task: {item[0]} | {item[1].strftime('%m-%d %H:%M')} -> {item[2].strftime('%m-%d %H:%M')}")

            elif choice == '4':
                task_id = int(input("Enter Task ID you completed: "))
                self.db.mark_completed(task_id)
                print("[Success] Great job! Task logged to your weekly progress.")

            elif choice == '5':
                self.analytics.generate_weekly_summary()

            elif choice == '6':
                print("Exiting...")
                break

if __name__ == "__main__":
    app = StudentApp()
    app.run()