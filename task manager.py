import sqlite3
import os
from datetime import datetime, date
from enum import Enum

class Status(Enum):
    PENDING = "pending"
    UNDERWAY = "underway"
    FINISHED = "finished"

class Priority(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4

class TaskManager:
    def __init__(self, db_name="tasks.db"):
        self.db_name = db_name
        self.conn = sqlite3.connect(db_name)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
        self._create_table()

    def _create_table(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'pending',
                priority INTEGER DEFAULT 2,
                due_date DATE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self.conn.commit()

    def create_task(self):
        """Create a new task."""
        print("\n--- Create New Task ---")
        title = input("Title: ").strip()
        if not title:
            print("Title cannot be empty.")
            return

        description = input("Description (optional): ").strip()

        # Status selection
        print("\nStatus:")
        print("1. Pending")
        print("2. Underway")
        print("3. Finished")
        status_choice = input("Choose status (1-3, default 1): ").strip()
        status_map = {"1": Status.PENDING, "2": Status.UNDERWAY, "3": Status.FINISHED}
        status = status_map.get(status_choice, Status.PENDING)

        # Priority selection
        print("\nPriority:")
        print("1. Low")
        print("2. Medium")
        print("3. High")
        print("4. Urgent")
        priority_choice = input("Choose priority (1-4, default 2): ").strip()
        priority_map = {
            "1": Priority.LOW,
            "2": Priority.MEDIUM,
            "3": Priority.HIGH,
            "4": Priority.URGENT
        }
        priority = priority_map.get(priority_choice, Priority.MEDIUM)

        # Due date
        due_date_str = input("Due date (YYYY-MM-DD, optional): ").strip()
        due_date = None
        if due_date_str:
            try:
                due_date = datetime.strptime(due_date_str, "%Y-%m-%d").date()
            except ValueError:
                print("Invalid date format. Task created without due date.")

        self.cursor.execute(
            """INSERT INTO tasks (title, description, status, priority, due_date)
               VALUES (?, ?, ?, ?, ?)""",
            (title, description, status.value, priority.value, due_date)
        )
        self.conn.commit()
        print(f"\nTask '{title}' created successfully! (ID: {self.cursor.lastrowid})")

    def edit_task(self):
        """Edit an existing task."""
        print("\n--- Edit Task ---")
        task_id = input("Enter task ID to edit: ").strip()
        if not task_id.isdigit():
            print("Invalid ID.")
            return

        self.cursor.execute("SELECT * FROM tasks WHERE id = ?", (int(task_id),))
        task = self.cursor.fetchone()

        if not task:
            print("Task not found.")
            return

        self._display_task(task)
        print("\nLeave blank to keep current value.\n")

        # Title
        new_title = input(f"New title [{task['title']}]: ").strip()
        title = new_title if new_title else task['title']

        # Description
        current_desc = task['description'] or ''
        new_desc = input(f"New description [{current_desc}]: ").strip()
        description = new_desc if new_desc else task['description']

        # Status
        print(f"Current status: {task['status']}")
        print("1. Pending  2. Underway  3. Finished")
        status_choice = input("New status (1-3): ").strip()
        status_map = {"1": "pending", "2": "underway", "3": "finished"}
        status = status_map.get(status_choice, task['status'])

        # Priority
        priority_labels = {1: "Low", 2: "Medium", 3: "High", 4: "Urgent"}
        print(f"Current priority: {priority_labels.get(task['priority'], task['priority'])}")
        print("1. Low  2. Medium  3. High  4. Urgent")
        priority_choice = input("New priority (1-4): ").strip()
        priority_map = {"1": 1, "2": 2, "3": 3, "4": 4}
        priority = priority_map.get(priority_choice, task['priority'])

        # Due date
        current_due = task['due_date'] or 'None'
        new_due = input(f"New due date [{current_due}] (YYYY-MM-DD): ").strip()
        if new_due:
            try:
                due_date = datetime.strptime(new_due, "%Y-%m-%d").date()
            except ValueError:
                print("Invalid date. Keeping original.")
                due_date = task['due_date']
        else:
            due_date = task['due_date']

        self.cursor.execute(
            """UPDATE tasks
               SET title = ?, description = ?, status = ?, priority = ?, due_date = ?,
                   updated_at = CURRENT_TIMESTAMP
               WHERE id = ?""",
            (title, description, status, priority, due_date, int(task_id))
        )
        self.conn.commit()
        print("\nTask updated successfully!")

    def exclude_task(self):
        """Delete a task."""
        print("\n--- Delete Task ---")
        task_id = input("Enter task ID to delete: ").strip()
        if not task_id.isdigit():
            print("Invalid ID.")
            return

        self.cursor.execute("SELECT * FROM tasks WHERE id = ?", (int(task_id),))
        task = self.cursor.fetchone()

        if not task:
            print("Task not found.")
            return

        self._display_task(task)
        confirm = input("\nAre you sure you want to delete this task? (y/n): ").strip().lower()

        if confirm == 'y':
            self.cursor.execute("DELETE FROM tasks WHERE id = ?", (int(task_id),))
            self.conn.commit()
            print("Task deleted successfully!")
        else:
            print("Deletion cancelled.")

    def list_tasks(self, tasks=None):
        """Display tasks in a formatted table."""
        if tasks is None:
            self.cursor.execute("SELECT * FROM tasks ORDER BY priority DESC, due_date ASC")
            tasks = self.cursor.fetchall()

        if not tasks:
            print("\nNo tasks found.")
            return

        print(f"\n{'ID':<5} {'Title':<25} {'Status':<12} {'Priority':<10} {'Due Date':<12} {'Description'}")
        print("-" * 95)

        priority_labels = {1: "Low", 2: "Medium", 3: "High", 4: "Urgent"}

        for task in tasks:
            due = task['due_date'] or "No date"
            desc = (task['description'] or "")[:30]
            priority_label = priority_labels.get(task['priority'], task['priority'])

            # Color coding for status (works in most terminals)
            status_display = task['status']
            if task['status'] == 'finished':
                status_display = f"\033[92m{task['status']}\033[0m"
            elif task['status'] == 'underway':
                status_display = f"\033[93m{task['status']}\033[0m"
            else:
                status_display = f"\033[90m{task['status']}\033[0m"

            print(f"{task['id']:<5} {task['title']:<25} {status_display:<22} {priority_label:<10} {due:<12} {desc}")

    def _display_task(self, task):
        """Display a single task's details."""
        priority_labels = {1: "Low", 2: "Medium", 3: "High", 4: "Urgent"}
        print(f"\n{'='*50}")
        print(f"ID: {task['id']}")
        print(f"Title: {task['title']}")
        print(f"Description: {task['description'] or 'N/A'}")
        print(f"Status: {task['status']}")
        print(f"Priority: {priority_labels.get(task['priority'], task['priority'])}")
        print(f"Due Date: {task['due_date'] or 'N/A'}")
        print(f"Created: {task['created_at']}")
        print(f"Updated: {task['updated_at']}")
        print(f"{'='*50}")

    def filter_tasks(self):
        """Filter tasks by various criteria."""
        print("\n--- Filter Tasks ---")
        print("1. By Status")
        print("2. By Priority")
        print("3. By Due Date")
        print("4. Overdue Tasks")
        print("5. Search by Title/Description")
        print("6. Combined Filters")

        choice = input("\nChoose filter type (1-6): ").strip()

        if choice == '1':
            self._filter_by_status()
        elif choice == '2':
            self._filter_by_priority()
        elif choice == '3':
            self._filter_by_due_date()
        elif choice == '4':
            self._filter_overdue()
        elif choice == '5':
            self._filter_by_search()
        elif choice == '6':
            self._filter_combined()
        else:
            print("Invalid option.")

    def _filter_by_status(self):
        print("\nStatus:")
        print("1. Pending")
        print("2. Underway")
        print("3. Finished")
        choice = input("Choose status (1-3): ").strip()
        status_map = {"1": "pending", "2": "underway", "3": "finished"}
        status = status_map.get(choice)

        if status:
            self.cursor.execute(
                "SELECT * FROM tasks WHERE status = ? ORDER BY priority DESC, due_date ASC",
                (status,)
            )
            self.list_tasks(self.cursor.fetchall())
        else:
            print("Invalid choice.")

    def _filter_by_priority(self):
        print("\nPriority:")
        print("1. Low")
        print("2. Medium")
        print("3. High")
        print("4. Urgent")
        choice = input("Choose priority (1-4): ").strip()
        priority_map = {"1": 1, "2": 2, "3": 3, "4": 4}
        priority = priority_map.get(choice)

        if priority:
            self.cursor.execute(
                "SELECT * FROM tasks WHERE priority = ? ORDER BY due_date ASC",
                (priority,)
            )
            self.list_tasks(self.cursor.fetchall())
        else:
            print("Invalid choice.")

    def _filter_by_due_date(self):
        print("\n1. Due today")
        print("2. Due this week")
        print("3. Due this month")
        print("4. Custom date range")
        choice = input("Choose option (1-4): ").strip()

        today = date.today()

        if choice == '1':
            self.cursor.execute(
                "SELECT * FROM tasks WHERE due_date = ? ORDER BY priority DESC",
                (today,)
            )
        elif choice == '2':
            week_later = today.replace(day=today.day + 7)
            self.cursor.execute(
                "SELECT * FROM tasks WHERE due_date BETWEEN ? AND ? ORDER BY due_date ASC",
                (today, week_later)
            )
        elif choice == '3':
            month_later = today.replace(month=today.month + 1 if today.month < 12 else 1)
            self.cursor.execute(
                "SELECT * FROM tasks WHERE due_date BETWEEN ? AND ? ORDER BY due_date ASC",
                (today, month_later)
            )
        elif choice == '4':
            start = input("Start date (YYYY-MM-DD): ").strip()
            end = input("End date (YYYY-MM-DD): ").strip()
            try:
                datetime.strptime(start, "%Y-%m-%d")
                datetime.strptime(end, "%Y-%m-%d")
                self.cursor.execute(
                    "SELECT * FROM tasks WHERE due_date BETWEEN ? AND ? ORDER BY due_date ASC",
                    (start, end)
                )
            except ValueError:
                print("Invalid date format.")
                return
        else:
            print("Invalid option.")
            return

        self.list_tasks(self.cursor.fetchall())

    def _filter_overdue(self):
        today = date.today()
        self.cursor.execute(
            "SELECT * FROM tasks WHERE due_date < ? AND status != 'finished' ORDER BY due_date ASC",
            (today,)
        )
        tasks = self.cursor.fetchall()
        if tasks:
            print(f"\n⚠️  OVERDUE TASKS ({len(tasks)} found):")
            self.list_tasks(tasks)
        else:
            print("\nNo overdue tasks!")

    def _filter_by_search(self):
        query = input("Search term: ").strip()
        if not query:
            print("Search term cannot be empty.")
            return

        search_term = f"%{query}%"
        self.cursor.execute(
            """SELECT * FROM tasks
               WHERE title LIKE ? OR description LIKE ?
               ORDER BY priority DESC, due_date ASC""",
            (search_term, search_term)
        )
        self.list_tasks(self.cursor.fetchall())

    def _filter_combined(self):
        """Apply multiple filters at once."""
        conditions = []
        params = []

        # Status filter
        print("\nStatus (leave blank to skip):")
        print("1. Pending  2. Underway  3. Finished")
        status_choice = input("Choice: ").strip()
        status_map = {"1": "pending", "2": "underway", "3": "finished"}
        if status_choice in status_map:
            conditions.append("status = ?")
            params.append(status_map[status_choice])

        # Priority filter
        print("\nPriority (leave blank to skip):")
        print("1. Low  2. Medium  3. High  4. Urgent")
        priority_choice = input("Choice: ").strip()
        priority_map = {"1": 1, "2": 2, "3": 3, "4": 4}
        if priority_choice in priority_map:
            conditions.append("priority = ?")
            params.append(priority_map[priority_choice])

        # Due date filter
        due_filter = input("\nShow only tasks with due date? (y/n): ").strip().lower()
        if due_filter == 'y':
            conditions.append("due_date IS NOT NULL")

        # Build query
        query = "SELECT * FROM tasks"
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY priority DESC, due_date ASC"

        self.cursor.execute(query, params)
        self.list_tasks(self.cursor.fetchall())

    def view_task_details(self):
        """View detailed information about a specific task."""
        task_id = input("Enter task ID: ").strip()
        if not task_id.isdigit():
            print("Invalid ID.")
            return

        self.cursor.execute("SELECT * FROM tasks WHERE id = ?", (int(task_id),))
        task = self.cursor.fetchone()

        if task:
            self._display_task(task)
        else:
            print("Task not found.")

    def show_statistics(self):
        """Display task statistics."""
        print("\n--- Task Statistics ---")

        # Count by status
        self.cursor.execute(
            "SELECT status, COUNT(*) as count FROM tasks GROUP BY status"
        )
        status_counts = self.cursor.fetchall()

        print("\nBy Status:")
        for row in status_counts:
            print(f"  {row['status'].capitalize()}: {row['count']}")

        # Count by priority
        self.cursor.execute(
            "SELECT priority, COUNT(*) as count FROM tasks GROUP BY priority ORDER BY priority DESC"
        )
        priority_counts = self.cursor.fetchall()

        priority_labels = {1: "Low", 2: "Medium", 3: "High", 4: "Urgent"}
        print("\nBy Priority:")
        for row in priority_counts:
            label = priority_labels.get(row['priority'], row['priority'])
            print(f"  {label}: {row['count']}")

        # Overdue count
        today = date.today()
        self.cursor.execute(
            "SELECT COUNT(*) as count FROM tasks WHERE due_date < ? AND status != 'finished'",
            (today,)
        )
        overdue = self.cursor.fetchone()['count']
        print(f"\nOverdue tasks: {overdue}")

        # Total
        self.cursor.execute("SELECT COUNT(*) as count FROM tasks")
        total = self.cursor.fetchone()['count']
        print(f"Total tasks: {total}")

    def close(self):
        """Close the database connection."""
        self.conn.close()

def main():
    tm = TaskManager()

    while True:
        print("\n" + "="*50)
        print("       TASK MANAGEMENT SYSTEM")
        print("="*50)
        print("1.  Create Task")
        print("2.  Edit Task")
        print("3.  Delete Task")
        print("4.  List All Tasks")
        print("5.  View Task Details")
        print("6.  Filter Tasks")
        print("7.  Statistics")
        print("8.  Exit")
        print("-"*50)

        choice = input("Choose an option (1-8): ").strip()

        if choice == '1':
            tm.create_task()
        elif choice == '2':
            tm.edit_task()
        elif choice == '3':
            tm.exclude_task()
        elif choice == '4':
            tm.list_tasks()
        elif choice == '5':
            tm.view_task_details()
        elif choice == '6':
            tm.filter_tasks()
        elif choice == '7':
            tm.show_statistics()
        elif choice == '8':
            print("\nGoodbye!")
            break
        else:
            print("Invalid option. Please try again.")

    tm.close()

if __name__ == "__main__":
    main()