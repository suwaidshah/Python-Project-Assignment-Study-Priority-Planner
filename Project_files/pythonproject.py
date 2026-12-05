"""Assignment & Study Priority Planner
A beginner-friendly terminal project using functions, lists, dictionaries,
loops, validation, and a CSV file for saving tasks.
"""
import csv
import os
from datetime import date, datetime
DATA_FILE = "tasks.csv"
CSV_FIELDS = [
    "task_id",
    "name",
    "subject",
    "task_type",
    "deadline",
    "importance",
    "difficulty",
    "estimated_hours",
    "status",
    "priority_score",
    "priority",
]
STATUSES = ["Pending", "In Progress", "Completed"]
def get_urgency_points(deadline_text):
    """Return urgency points using whole calendar days from today."""
    deadline = datetime.strptime(deadline_text, "%Y-%m-%d").date()
    days_left = (deadline - date.today()).days
    if days_left <= 1:
        return 4
    if days_left <= 3:
        return 3
    if days_left <= 7:
        return 2
    return 1
def get_importance_points(importance):
    if importance == "Low":
        return 1
    if importance == "Medium":
        return 2
    return 3
def get_difficulty_points(difficulty):
    if difficulty == "Easy":
        return 1
    if difficulty == "Medium":
        return 2
    return 3
def get_effort_points(hours):
    if hours <= 2:
        return 1
    if hours <= 5:
        return 2
    if hours <= 8:
        return 3
    return 4
def calculate_priority(deadline, importance, difficulty, hours):
    score = (
        get_urgency_points(deadline)
        + get_importance_points(importance)
        + get_difficulty_points(difficulty)
        + get_effort_points(hours)
    )
    if score <= 6:
        priority = "Low"
    elif score <= 10:
        priority = "Medium"
    else:
        priority = "High"

    return score, priority
def ask_non_empty(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("This field cannot be blank.")
def ask_choice(prompt, choices):
    options = ", ".join(choices)
    while True:
        value = input(f"{prompt} ({options}): ").strip().title()
        if value in choices:
            return value
        print(f"Please enter one of: {options}.")
def ask_deadline(prompt="Deadline (YYYY-MM-DD): "):
    while True:
        value = input(prompt).strip()
        try:
            chosen_date = datetime.strptime(value, "%Y-%m-%d").date()
            if chosen_date >= date.today():
                return chosen_date.isoformat()
            print("Deadline cannot be in the past.")
        except ValueError:
            print("Enter a real date in YYYY-MM-DD format.")
def ask_hours(prompt="Estimated hours: "):
    while True:
        try:
            hours = float(input(prompt).strip())
            if hours > 0:
                return hours
            print("Hours must be greater than zero.")
        except ValueError:
            print("Enter a number greater than zero.")
def next_task_id(tasks):
    largest_number = 0
    for task in tasks:
        task_id = task.get("task_id", "")
        if task_id.startswith("T") and task_id[1:].isdigit():
            largest_number = max(largest_number, int(task_id[1:]))
    return f"T{largest_number + 1:03d}"
def refresh_priority(task):
    score, priority = calculate_priority(
        task["deadline"],
        task["importance"],
        task["difficulty"],
        float(task["estimated_hours"]),
    )
    task["priority_score"] = score
    task["priority"] = priority
def add_task(tasks):
    print("\n--- Add a Task ---")
    task = {
        "task_id": next_task_id(tasks),
        "name": ask_non_empty("Task name: "),
        "subject": ask_non_empty("Subject: "),
        "task_type": ask_non_empty("Task type (assignment, quiz, viva, etc.): "),
        "deadline": ask_deadline(),
        "importance": ask_choice("Importance", ["Low", "Medium", "High"]),
        "difficulty": ask_choice("Difficulty", ["Easy", "Medium", "Hard"]),
        "estimated_hours": ask_hours(),
        "status": "Pending",
        "priority_score": 0,
        "priority": "Low",
    }
    refresh_priority(task)
    tasks.append(task)
    print(f"Saved in this session as {task['task_id']}: {task['priority']} priority (score {task['priority_score']}).")
def print_tasks(tasks):
    if not tasks:
        print("No tasks to show.")
        return
    print("\nID    | Deadline   | Priority | Score | Status      | Subject | Task")
    print("-" * 83)
    for task in tasks:
        print(
            f"{task['task_id']:<5} | {task['deadline']:<10} | "
            f"{task['priority']:<8} | {int(task['priority_score']):>5} | "
            f"{task['status']:<11} | {task['subject']:<7} | {task['name']}"
        )
def find_task(tasks, task_id):
    for task in tasks:
        if task["task_id"].lower() == task_id.lower():
            return task
    return None
def ask_task(tasks):
    if not tasks:
        print("There are no tasks yet.")
        return None
    task_id = input("Enter task ID (for example, T001): ").strip()
    task = find_task(tasks, task_id)
    if task is None:
        print("No task found with that ID.")
    return task
def update_task(tasks):
    task = ask_task(tasks)
    if task is None:
        return
    print("Press Enter to keep a value. Update each field below.")
    value = input(f"Name [{task['name']}]: ").strip()
    if value:
        task["name"] = value
    value = input(f"Subject [{task['subject']}]: ").strip()
    if value:
        task["subject"] = value
    value = input(f"Task type [{task['task_type']}]: ").strip()
    if value:
        task["task_type"] = value
    if input(f"Change deadline? Current {task['deadline']} (y/N): ").strip().lower() == "y":
        task["deadline"] = ask_deadline()
    if input(f"Change importance? Current {task['importance']} (y/N): ").strip().lower() == "y":
        task["importance"] = ask_choice("Importance", ["Low", "Medium", "High"])
    if input(f"Change difficulty? Current {task['difficulty']} (y/N): ").strip().lower() == "y":
        task["difficulty"] = ask_choice("Difficulty", ["Easy", "Medium", "Hard"])
    if input(f"Change estimated hours? Current {task['estimated_hours']} (y/N): ").strip().lower() == "y":
        task["estimated_hours"] = ask_hours()
    refresh_priority(task)
    print(f"Updated {task['task_id']}; new priority is {task['priority']} (score {task['priority_score']}).")
def change_status(tasks):
    task = ask_task(tasks)
    if task is None:
        return
    task["status"] = ask_choice("New status", STATUSES)
    print(f"{task['task_id']} is now {task['status']}.")
def delete_task(tasks):
    task = ask_task(tasks)
    if task is None:
        return
    confirm = input(f"Delete {task['task_id']} - {task['name']}? (y/N): ").strip().lower()
    if confirm == "y":
        tasks.remove(task)
        print("Task deleted.")
    else:
        print("Delete cancelled.")
def rank_active_tasks(tasks):
    active_tasks = [task for task in tasks if task["status"] != "Completed"]
    return sorted(active_tasks, key=lambda task: (-int(task["priority_score"]), task["deadline"], task["task_id"]))
def show_priority_ranking(tasks):
    print("\n--- Active Tasks by Priority ---")
    print_tasks(rank_active_tasks(tasks))
def search_tasks(tasks):
    phrase = input("Search task name or subject: ").strip().lower()
    matches = [
        task for task in tasks
        if phrase in task["name"].lower() or phrase in task["subject"].lower()
    ]
    print_tasks(matches)
def filter_tasks(tasks):
    field = ask_choice("Filter by", ["Status", "Priority", "Subject"])
    if field == "Status":
        value = ask_choice("Status", STATUSES)
        matches = [task for task in tasks if task["status"] == value]
    elif field == "Priority":
        value = ask_choice("Priority", ["Low", "Medium", "High"])
        matches = [task for task in tasks if task["priority"] == value]
    else:
        value = input("Subject contains: ").strip().lower()
        matches = [task for task in tasks if value in task["subject"].lower()]
    print_tasks(matches)
def sort_tasks(tasks):
    field = ask_choice("Sort by", ["Priority", "Deadline"])
    active_tasks = [task for task in tasks if task["status"] != "Completed"]
    if field == "Priority":
        ordered = sorted(active_tasks, key=lambda task: (-int(task["priority_score"]), task["deadline"], task["task_id"]))
    else:
        ordered = sorted(active_tasks, key=lambda task: (task["deadline"], task["task_id"]))
    print_tasks(ordered)
def show_workload_summary(tasks):
    completed = [task for task in tasks if task["status"] == "Completed"]
    active = [task for task in tasks if task["status"] != "Completed"]
    pending = sum(1 for task in tasks if task["status"] == "Pending")
    in_progress = sum(1 for task in tasks if task["status"] == "In Progress")
    active_hours = sum(float(task["estimated_hours"]) for task in active)
    high_priority = sum(1 for task in active if task["priority"] == "High")
    print("\n--- Workload Summary ---")
    print(f"All tasks: {len(tasks)}")
    print(f"Pending: {pending} | In progress: {in_progress} | Completed: {len(completed)}")
    print(f"Active estimated hours: {active_hours:g}")
    print(f"Active high-priority tasks: {high_priority}")
def load_tasks(filename=DATA_FILE):
    if not os.path.exists(filename):
        return []
    tasks = []
    try:
        with open(filename, "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                try:
                    if not row.get("task_id") or not row.get("name"):
                        raise ValueError("missing ID or name")
                    row["estimated_hours"] = float(row["estimated_hours"])
                    if row["estimated_hours"] <= 0:
                        raise ValueError("hours must be positive")
                    if row["importance"] not in ["Low", "Medium", "High"]:
                        raise ValueError("invalid importance")
                    if row["difficulty"] not in ["Easy", "Medium", "Hard"]:
                        raise ValueError("invalid difficulty")
                    row["status"] = row["status"] if row["status"] in STATUSES else "Pending"
                    refresh_priority(row)
                    tasks.append(row)
                except (KeyError, TypeError, ValueError):
                    print("Skipped a CSV row with invalid task data.")
    except (OSError, csv.Error) as error:
        print(f"Could not read the task file: {error}")
    return tasks
def save_tasks(tasks, filename=DATA_FILE):
    try:
        with open(filename, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
            writer.writeheader()
            writer.writerows(tasks)
        print(f"Saved {len(tasks)} task(s) to {filename}.")
        return True
    except (OSError, csv.Error) as error:
        print(f"Could not save the task file: {error}")
        return False
def show_menu():
    print("\n=== Assignment & Study Priority Planner ===")
    print("1. Add task")
    print("2. View all tasks")
    print("3. View active priority ranking")
    print("4. Update task")
    print("5. Change task status")
    print("6. Delete task")
    print("7. Search tasks")
    print("8. Filter tasks")
    print("9. Sort active tasks")
    print("10. Workload summary")
    print("11. Save and exit")
def main():
    tasks = load_tasks()
    print(f"Loaded {len(tasks)} task(s).")
    while True:
        show_menu()
        choice = input("Choose an option: ").strip()
        if choice == "1":
            add_task(tasks)
        elif choice == "2":
            print_tasks(tasks)
        elif choice == "3":
            show_priority_ranking(tasks)
        elif choice == "4":
            update_task(tasks)
        elif choice == "5":
            change_status(tasks)
        elif choice == "6":
            delete_task(tasks)
        elif choice == "7":
            search_tasks(tasks)
        elif choice == "8":
            filter_tasks(tasks)
        elif choice == "9":
            sort_tasks(tasks)
        elif choice == "10":
            show_workload_summary(tasks)
        elif choice == "11":
            save_tasks(tasks)
            print("Good luck with your studies. Goodbye!")
            break
        else:
            print("Choose a menu number from 1 to 11.")
        if choice in ["1", "4", "5", "6"]:
            save_tasks(tasks)
if __name__ == "__main__":
    main()
