import argparse
import os
import sys
from models import TaskManager
from storage import JSONStorage
import ui
from ui import Colors, colorize
from interactive import interactive_menu

DEFAULT_FILENAME = "todo.json"

def main():
    parser = argparse.ArgumentParser(
        description="Command-Line To-Do List Application with JSON Persistence",
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    # Global options
    parser.add_argument(
        "--file", "-f",
        default=DEFAULT_FILENAME,
        help=f"Path to JSON database file (default: {DEFAULT_FILENAME})"
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI color output"
    )

    subparsers = parser.add_subparsers(dest="command", help="Subcommands")

    # ADD command
    add_parser = subparsers.add_parser("add", help="Add a new task")
    add_parser.add_argument("title", type=str, help="Task title")
    add_parser.add_argument("--desc", "-d", type=str, default="", help="Detailed description")
    add_parser.add_argument(
        "--priority", "-p",
        choices=["low", "medium", "high"],
        default="medium",
        help="Task priority (default: medium)"
    )
    add_parser.add_argument("--due", type=str, help="Due date in YYYY-MM-DD format")
    add_parser.add_argument("--tags", "-t", nargs="+", help="Tags for categorization")

    # LIST command
    list_parser = subparsers.add_parser("list", help="List and filter tasks")
    list_parser.add_argument(
        "--status", "-s",
        choices=["pending", "in-progress", "completed"],
        help="Filter by status"
    )
    list_parser.add_argument(
        "--priority", "-p",
        choices=["low", "medium", "high"],
        help="Filter by priority"
    )
    list_parser.add_argument("--tag", "-t", type=str, help="Filter by tag")
    list_parser.add_argument("--search", "-q", type=str, help="Search terms in title or description")
    list_parser.add_argument(
        "--sort",
        choices=["due", "priority", "created", "updated", "status"],
        help="Sort field"
    )

    # DONE command
    done_parser = subparsers.add_parser("done", help="Quickly mark a task as completed")
    done_parser.add_argument("id", type=int, help="Task ID")

    # EDIT command
    edit_parser = subparsers.add_parser("edit", help="Edit an existing task")
    edit_parser.add_argument("id", type=int, help="Task ID")
    edit_parser.add_argument("--title", type=str, help="New title")
    edit_parser.add_argument("--desc", "-d", type=str, help="New description")
    edit_parser.add_argument(
        "--status", "-s",
        choices=["pending", "in-progress", "completed"],
        help="New status"
    )
    edit_parser.add_argument(
        "--priority", "-p",
        choices=["low", "medium", "high"],
        help="New priority"
    )
    edit_parser.add_argument(
        "--due",
        type=str,
        help="New due date YYYY-MM-DD. Use 'clear' or 'none' to remove."
    )
    edit_parser.add_argument(
        "--tags", "-t",
        nargs="*",
        help="New tags list. Omit arguments to clear tags."
    )

    # DELETE command
    delete_parser = subparsers.add_parser("delete", help="Delete a task")
    delete_parser.add_argument("id", type=int, help="Task ID")
    delete_parser.add_argument(
        "--yes", "-y",
        action="store_true",
        help="Skip confirmation prompt"
    )

    # STATS command
    subparsers.add_parser("stats", help="Show task database metrics dashboard")

    # CLEAR command
    subparsers.add_parser("clear", help="Clear all completed tasks")

    # Parse arguments
    args = parser.parse_args()

    # Apply configuration overrides
    if args.no_color:
        Colors.disable_colors()

    # Load tasks
    storage = JSONStorage(args.file)
    manager = TaskManager()
    manager.load_from_list_of_dicts(storage.load())

    # Dispatch commands
    if args.command is None:
        # Start interactive mode if run without a subcommand
        try:
            interactive_menu(manager, storage)
        except KeyboardInterrupt:
            print(colorize("\n\nSession interrupted. Saving tasks and exiting...", Colors.YELLOW))
            storage.save(manager.to_list_of_dicts())
            sys.exit(0)
        return

    try:
        if args.command == "add":
            task = manager.add_task(
                title=args.title,
                description=args.desc,
                priority=args.priority,
                due_date=args.due,
                tags=args.tags
            )
            storage.save(manager.to_list_of_dicts())
            print(colorize(f"Added task #{task.id:02d}: '{task.title}'", Colors.GREEN))

        elif args.command == "list":
            tasks = manager.list_tasks(
                status=args.status,
                priority=args.priority,
                tag=args.tag,
                search=args.search,
                sort_by=args.sort
            )
            print(ui.render_tasks_to_table(tasks))

        elif args.command == "done":
            task = manager.update_task(args.id, status="completed")
            storage.save(manager.to_list_of_dicts())
            print(colorize(f"Task #{task.id:02d} completed: '{task.title}'", Colors.GREEN))

        elif args.command == "edit":
            updates = {}
            if args.title is not None:
                updates["title"] = args.title
            if args.desc is not None:
                updates["description"] = args.desc
            if args.status is not None:
                updates["status"] = args.status
            if args.priority is not None:
                updates["priority"] = args.priority
            
            if args.due is not None:
                if args.due.lower() in ("clear", "none", ""):
                    updates["due_date"] = None
                else:
                    updates["due_date"] = args.due
                    
            if args.tags is not None:
                updates["tags"] = args.tags

            if not updates:
                print(colorize("No modifications specified.", Colors.YELLOW))
                sys.exit(0)

            task = manager.update_task(args.id, **updates)
            storage.save(manager.to_list_of_dicts())
            print(colorize(f"Task #{task.id:02d} updated successfully.", Colors.GREEN))

        elif args.command == "delete":
            task = manager.get_task(args.id)
            if not task:
                print(colorize(f"Error: Task with ID {args.id} not found.", Colors.RED))
                sys.exit(1)

            if not args.yes:
                confirm = input(colorize(f"Are you sure you want to delete task #{task.id:02d} '{task.title}'? (y/N): ", Colors.BOLD + Colors.YELLOW))
                if confirm.lower().strip() != "y":
                    print(colorize("Deletion cancelled.", Colors.YELLOW))
                    sys.exit(0)

            manager.delete_task(args.id)
            storage.save(manager.to_list_of_dicts())
            print(colorize(f"Task #{task.id:02d} deleted successfully.", Colors.GREEN))

        elif args.command == "stats":
            stats = manager.get_stats()
            print(ui.render_stats_dashboard(stats))

        elif args.command == "clear":
            count = manager.clear_completed()
            if count > 0:
                storage.save(manager.to_list_of_dicts())
                print(colorize(f"Cleared {count} completed task(s).", Colors.GREEN))
            else:
                print(colorize("No completed tasks to clear.", Colors.YELLOW))

    except (ValueError, KeyError, IOError) as e:
        print(colorize(f"Error: {e}", Colors.RED))
        sys.exit(1)

if __name__ == "__main__":
    main()
