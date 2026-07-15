# 📝 Command-Line To-Do List Application

A professional, feature-rich command-line To-Do list manager built entirely in Python using standard libraries. It features atomic file-based JSON persistence, advanced filtering, a beautiful Unicode-rendered table formatting layout, a metrics dashboard, and an interactive text-based user interface (TUI).

---

## 🌟 Key Features

1. **Robust JSON Persistence**: Tasks are saved locally to `todo.json`. Updates use a "write-to-temp-then-replace" atomic write pattern to guarantee data safety and prevent file corruption.
2. **Dual-Mode Control**:
   - **CLI Mode**: Run explicit command-line subcommands with flags for quick scripts, integration, and command-line speed.
   - **Interactive TUI Mode**: An interactive, menu-driven terminal experience with text forms and filter controls if launched with no arguments.
3. **Advanced Filtering & Sorting**: Easily query tasks by status, priority, or tags. Sort by due dates, priority levels, or creation dates.
4. **Rich Terminal Aesthetics**: Custom table renders, status badges, and color formatting utilizing raw ANSI escape sequences.
5. **Zero External Dependencies**: Standard library only. Runs instantly on any system with Python 3.8+.
6. **Fully Tested**: Includes a robust unit test suite covering task management, edge-case validation, and storage robustness.

---

## 🚀 Quick Start

Ensure you have Python 3.8+ installed.

1. **Clone or locate the directory**:
   ```bash
   cd pro-todo
   ```

2. **Launch Interactive TUI Mode**:
   ```bash
   python todo.py
   ```

3. **Run Unit Tests**:
   ```bash
   python -m unittest test_todo.py
   ```

---

## 💻 CLI Mode Reference

### ➕ 1. Add a Task
Add a task with a title, optional description, priority (low, medium, high), due date (YYYY-MM-DD), and tags.
```bash
python todo.py add "Buy groceries" --desc "Milk, bread, and fruits" --priority high --due 2026-08-01 --tags shopping food
```

### 📋 2. List & Filter Tasks
List all tasks in a beautifully formatted table. You can filter by status, priority, or tag, search task text, and sort the result.
```bash
# List all tasks
python todo.py list

# Filter pending tasks of high priority
python todo.py list --status pending --priority high

# Search for "groceries" and sort by due date
python todo.py list --search "groceries" --sort due
```

### ➔ 3. Edit a Task
Modify any task fields. Use `clear` or `none` with `--due` to remove a due date.
```bash
python todo.py edit 1 --title "Buy whole-grain bread" --priority medium --due clear
```

### ✔ 4. Complete a Task
Quickly toggle a task's status to completed.
```bash
python todo.py done 1
```

### ❌ 5. Delete a Task
Delete a task by its ID. (Pass `-y` or `--yes` to skip the confirmation prompt).
```bash
python todo.py delete 1
```

### 📊 6. Database Metrics
View task progress and database metrics inside a clean dashboard.
```bash
python todo.py stats
```

### 🧹 7. Clean Completed Tasks
Clear all completed tasks from the database at once.
```bash
python todo.py clear
```

---

## 🎨 Interactive TUI Mode

Run `python todo.py` without arguments to launch the text user interface. You will be greeted with a command console:

```
===============================================
       ✓ COMMAND-LINE TO-DO MANAGER TUI ✓      
===============================================
╭────┬──────────┬─────────────────────────────┬──────────┬────────────┬────────────────╮
│ ID │  Status  │ Title                       │ Priority │  Due Date  │ Tags           │
├────┼──────────┼─────────────────────────────┼──────────┼────────────┼────────────────┤
│ 02 │  ⌛ Wait  │ Second Task                 │   HIGH   │ 2026-08-31 │ homework, code │
╰────┴──────────┴─────────────────────────────┴──────────┴────────────┴────────────────╯

  [a] Add Task
  [v] View/Manage Task (by ID)
  [f] Filter & Sort Tasks
  [s] Show Statistics Dashboard
  [c] Clear Completed Tasks
  [x] Save & Exit

Select Action: 
```

- **Add Task**: Prompts for details sequentially.
- **View/Manage Task**: Shows a task card and lets you change status, edit details, or delete the task.
- **Filter & Sort**: Change the active status/priority/tag filters and sorting criteria, updating the displayed table automatically.
- **Statistics**: Shows task completion rate, a progress bar, and list of counts.
- **Save & Exit**: Atomically writes changes to disk and exits.

---

## 🛠 File Layout
* `todo.py`: Subcommand router and CLI main entrypoint.
* `models.py`: Data structure definitions and query logic (`Task`, `TaskManager`).
* `storage.py`: Safe JSON load/save operations with corruption avoidance.
* `ui.py`: Core CLI layout templates (tables, dashboards, details card).
* `interactive.py`: Console loops, form prompt structures, and interactive flows.
* `test_todo.py`: Full unittest suite.
