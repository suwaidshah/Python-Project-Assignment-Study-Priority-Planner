from datetime import date, datetime
import math
from pathlib import Path

from flask import Flask, jsonify, render_template, request

import pythonproject

app = Flask(__name__)

# The browser and terminal planner use the same CSV file.
DATA_FILE = Path(__file__).with_name("tasks.csv")
VALID_IMPORTANCE = ["Low", "Medium", "High"]
VALID_DIFFICULTY = ["Easy", "Medium", "Hard"]
VALID_STATUSES = ["Pending", "In Progress", "Completed"]


@app.route("/")
def home():
    return render_template("index.html")


def task_to_web(task, created_at=0):
    """Convert one CSV task dictionary into the field names used by JavaScript."""
    return {
        "id": task["task_id"],
        "name": task["name"],
        "subject": task["subject"],
        "taskType": task["task_type"],
        "deadline": task["deadline"],
        "importance": task["importance"],
        "difficulty": task["difficulty"],
        "hours": float(task["estimated_hours"]),
        "status": task["status"],
        "score": int(task["priority_score"]),
        "priority": task["priority"],
        # CSV does not store a timestamp, so file order is used for this UI sort.
        "createdAt": created_at,
    }


def all_tasks_response(tasks, message=None, status=200):
    result = {"tasks": [task_to_web(task, index) for index, task in enumerate(tasks)]}
    if message:
        result["message"] = message
    return jsonify(result), status


def read_tasks():
    """Load current CSV rows for every API operation."""
    return pythonproject.load_tasks(str(DATA_FILE))


def save_tasks(tasks):
    """Save through the planner's shared CSV helper and report write failures."""
    if not pythonproject.save_tasks(tasks, str(DATA_FILE)):
        return False
    return True


def clean_task_fields(data):
    """Validate browser fields on the server before they reach the CSV file."""
    if not isinstance(data, dict):
        raise ValueError("Send task details as a JSON object.")

    name = str(data.get("name", "")).strip()
    subject = str(data.get("subject", "")).strip()
    task_type = str(data.get("taskType", "")).strip()
    deadline_text = str(data.get("deadline", "")).strip()
    importance = str(data.get("importance", "")).strip().title()
    difficulty = str(data.get("difficulty", "")).strip().title()

    if not name or len(name) > 100:
        raise ValueError("Task name is required and must be 100 characters or fewer.")
    if not subject or len(subject) > 60:
        raise ValueError("Subject is required and must be 60 characters or fewer.")
    if not task_type or len(task_type) > 50:
        raise ValueError("Task type is required and must be 50 characters or fewer.")
    if importance not in VALID_IMPORTANCE:
        raise ValueError("Choose Low, Medium, or High importance.")
    if difficulty not in VALID_DIFFICULTY:
        raise ValueError("Choose Easy, Medium, or Hard difficulty.")

    try:
        deadline = datetime.strptime(deadline_text, "%Y-%m-%d").date()
    except ValueError as error:
        raise ValueError("Enter a real deadline in YYYY-MM-DD format.") from error
    if deadline < date.today():
        raise ValueError("Deadline cannot be in the past.")

    try:
        hours = float(data.get("hours"))
    except (TypeError, ValueError) as error:
        raise ValueError("Estimated hours must be a number greater than zero.") from error
    if not math.isfinite(hours) or hours <= 0:
        raise ValueError("Estimated hours must be a finite number greater than zero.")

    return {
        "name": name,
        "subject": subject,
        "task_type": task_type,
        "deadline": deadline.isoformat(),
        "importance": importance,
        "difficulty": difficulty,
        "estimated_hours": hours,
    }


def persist_or_error(tasks):
    if not save_tasks(tasks):
        return jsonify({"error": "Could not save tasks.csv. Your changes were not confirmed."}), 500
    return None


@app.route("/api/tasks", methods=["GET"])
def get_tasks():
    return all_tasks_response(read_tasks())


@app.route("/api/tasks", methods=["POST"])
def create_task():
    try:
        fields = clean_task_fields(request.get_json(silent=True))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    tasks = read_tasks()
    task = {
        "task_id": pythonproject.next_task_id(tasks),
        **fields,
        "status": "Pending",
        "priority_score": 0,
        "priority": "Low",
    }
    pythonproject.refresh_priority(task)
    tasks.append(task)

    error_response = persist_or_error(tasks)
    if error_response:
        return error_response
    return all_tasks_response(tasks, "Task saved to tasks.csv.", 201)


@app.route("/api/tasks/<task_id>", methods=["PUT"])
def update_task(task_id):
    tasks = read_tasks()
    task = next((item for item in tasks if item["task_id"].upper() == task_id.upper()), None)
    if task is None:
        return jsonify({"error": f"Task {task_id} was not found."}), 404

    try:
        fields = clean_task_fields(request.get_json(silent=True))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    task.update(fields)
    pythonproject.refresh_priority(task)
    error_response = persist_or_error(tasks)
    if error_response:
        return error_response
    return all_tasks_response(tasks, f"{task['task_id']} updated in tasks.csv.")


@app.route("/api/tasks/<task_id>/status", methods=["PATCH"])
def change_task_status(task_id):
    tasks = read_tasks()
    task = next((item for item in tasks if item["task_id"].upper() == task_id.upper()), None)
    if task is None:
        return jsonify({"error": f"Task {task_id} was not found."}), 404

    data = request.get_json(silent=True)
    status = str(data.get("status", "")).strip().title() if isinstance(data, dict) else ""
    if status not in VALID_STATUSES:
        return jsonify({"error": "Choose Pending, In Progress, or Completed."}), 400

    task["status"] = status
    error_response = persist_or_error(tasks)
    if error_response:
        return error_response
    return all_tasks_response(tasks, f"{task['task_id']} status saved to tasks.csv.")


@app.route("/api/tasks/<task_id>", methods=["DELETE"])
def delete_task(task_id):
    tasks = read_tasks()
    kept_tasks = [item for item in tasks if item["task_id"].upper() != task_id.upper()]
    if len(kept_tasks) == len(tasks):
        return jsonify({"error": f"Task {task_id} was not found."}), 404

    error_response = persist_or_error(kept_tasks)
    if error_response:
        return error_response
    return all_tasks_response(kept_tasks, f"{task_id.upper()} deleted from tasks.csv.")


if __name__ == "__main__":
    # Run locally for the project demo; do not expose the development server publicly.
    app.run(debug=True)
