# Assignment & Study Priority Planner

A Python project that helps students organize academic tasks and decide what to work on first. It includes a terminal planner and a Flask browser interface.

![Program flowchart](FLOWCHART%20OF%20PROGRAM.png)

## Features

- Add, view, update, change status, and delete tasks
- Calculate priority from urgency, importance, difficulty, and estimated effort
- Search, filter, and sort tasks
- View a workload summary
- Save tasks in `tasks.csv`
- Use the browser interface with the same CSV file; the browser keeps a JSON mirror in localStorage

## Project files

- `Project_files/` contains the Python planner, Flask app, browser files, and `tasks.csv`
- `VScode_Evidence/` contains screenshots of project evidence
- The project report, presentation, and flowchart are in the repository’s top level

## Run the terminal planner

From the repository folder:

```bash
cd Project_files
python3 pythonproject.py
```

## Run the browser interface

In a terminal:

```bash
cd Project_files
python3 -m pip install -r requirements.txt
python3 webapp.py
```

Then open `http://127.0.0.1:5000` in your browser.

The terminal and browser planner use the same `tasks.csv` file. Use one interface at a time so one version doesn’t overwrite newer changes from the other.