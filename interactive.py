import os
import sys
from models import Task, TaskManager
from storage import JSONStorage
import ui
from ui import Colors, colorize

def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")

def wait_for_enter(message="Press Enter to continue..."):
    input("\n" + colorize(message, Colors.DIM))

def prompt_choice(options: dict, prompt_text="Choose an option"):
    """
    options: dictionary of {key: description}
    """
    for key, desc in options.items():
        print(f"  [{colorize(key, Colors.BOLD + Colors.CYAN)}] {desc}")
    
    while True:
        choice = input(f"\n{colorize(prompt_text, Colors.BOLD)}: ").strip().lower()
        if choice in options:
            return choice
        print(colorize("Invalid option. Please try again.", Colors.RED))

def interactive_menu(manager: TaskManager, storage: JSONStorage):
    # Filter state
    status_filter = None
    priority_filter = None
    tag_filter = None
    sort_by = None
    search_query = None

    while True:
        clear_screen()
        
        # Banner
        print(colorize("===============================================", Colors.CYAN))
        print(colorize("       ✓ COMMAND-LINE TO-DO MANAGER TUI ✓      ", Colors.BOLD + Colors.CYAN))
        print(colorize("===============================================", Colors.CYAN))
        
        # Active Filters Status
        active_filters = []
        if status_filter: active_filters.append(f"status={status_filter}")
        if priority_filter: active_filters.append(f"priority={priority_filter}")
        if tag_filter: active_filters.append(f"tag={tag_filter}")
        if search_query: active_filters.append(f"search='{search_query}'")
        if sort_by: active_filters.append(f"sorted_by={sort_by}")
        
        if active_filters:
            filter_str = ", ".join(active_filters)
            print(colorize(f"Active filters: {filter_str}", Colors.YELLOW))
        
        # Print list of tasks
        tasks = manager.list_tasks(
            status=status_filter,
            priority=priority_filter,
            tag=tag_filter,
            search=search_query,
            sort_by=sort_by
        )
        print(ui.render_tasks_to_table(tasks))
        print()

        # Options
        main_options = {
            "a": "Add Task",
            "v": "View/Manage Task (by ID)",
            "f": "Filter & Sort Tasks",
            "s": "Show Statistics Dashboard",
            "c": "Clear Completed Tasks",
            "x": "Save & Exit"
        }
        
        choice = prompt_choice(main_options, "Select Action")

        if choice == "a":
            # Add Task
            clear_screen()
            print(colorize("--- ADD NEW TASK ---", Colors.BOLD + Colors.CYAN))
            
            title = input("Enter Task Title (Required): ").strip()
            if not title:
                print(colorize("\nError: Task title cannot be empty!", Colors.RED))
                wait_for_enter()
                continue
                
            description = input("Enter Description (Optional): ").strip()
            
            # Priority selection
            print("\nSelect Priority:")
            priority_opt = {"1": "Low", "2": "Medium", "3": "High"}
            p_choice = prompt_choice(priority_opt, "Priority", )
            priority_map = {"1": "low", "2": "medium", "3": "high"}
            priority = priority_map[p_choice]
            
            due_date = input("\nEnter Due Date YYYY-MM-DD (Optional, Enter to skip): ").strip() or None
            
            tags_input = input("Enter Tags (comma separated, Enter to skip): ").strip()
            tags = [t.strip() for t in tags_input.split(",") if t.strip()] if tags_input else []
            
            try:
                task = manager.add_task(
                    title=title,
                    description=description,
                    priority=priority,
                    due_date=due_date,
                    tags=tags
                )
                storage.save(manager.to_list_of_dicts())
                print(colorize(f"\nTask #{task.id:02d} successfully added!", Colors.GREEN))
            except ValueError as e:
                print(colorize(f"\nError: {e}", Colors.RED))
            wait_for_enter()

        elif choice == "v":
            # View/Manage Task details
            if not manager.tasks:
                print(colorize("No tasks exist to view.", Colors.YELLOW))
                wait_for_enter()
                continue
                
            task_id_str = input(colorize("Enter Task ID: ", Colors.BOLD)).strip()
            if not task_id_str.isdigit():
                print(colorize("Invalid ID format. Must be a number.", Colors.RED))
                wait_for_enter()
                continue
                
            task_id = int(task_id_str)
            task = manager.get_task(task_id)
            if not task:
                print(colorize(f"Task with ID {task_id} not found.", Colors.RED))
                wait_for_enter()
                continue
                
            # Details sub-loop
            while True:
                clear_screen()
                print(ui.render_task_card(task))
                print()
                
                detail_options = {
                    "s": "Toggle Status (pending -> in-progress -> completed)",
                    "e": "Edit Fields",
                    "d": "Delete Task",
                    "b": "Back to Main Menu"
                }
                
                sub_choice = prompt_choice(detail_options, f"Task #{task.id:02d} Actions")
                
                if sub_choice == "s":
                    # Cycle status
                    status_cycle = {
                        "pending": "in-progress",
                        "in-progress": "completed",
                        "completed": "pending"
                    }
                    new_status = status_cycle[task.status]
                    manager.update_task(task.id, status=new_status)
                    storage.save(manager.to_list_of_dicts())
                    print(colorize(f"Status updated to: {new_status}", Colors.GREEN))
                    wait_for_enter()
                    
                elif sub_choice == "e":
                    # Edit task fields
                    clear_screen()
                    print(colorize(f"--- EDITING TASK #{task.id:02d} ---", Colors.BOLD + Colors.CYAN))
                    print(colorize("Leave blank/press enter to keep current value.\n", Colors.DIM))
                    
                    new_title = input(f"Title [{task.title}]: ").strip()
                    new_desc = input(f"Description [{task.description}]: ").strip()
                    
                    print(f"Priority [{task.priority}]. Select priority number or press enter to keep:")
                    print("  [1] Low  [2] Medium  [3] High")
                    p_input = input("Priority selection: ").strip()
                    new_p = None
                    if p_input in ("1", "2", "3"):
                        new_p = {"1": "low", "2": "medium", "3": "high"}[p_input]
                        
                    new_due = input(f"Due Date YYYY-MM-DD (currently {task.due_date or 'none'}, type 'clear' to remove): ").strip()
                    
                    current_tags_str = ", ".join(task.tags)
                    new_tags_str = input(f"Tags (comma separated) [{current_tags_str}]: ").strip()
                    
                    # Construct updates
                    updates = {}
                    if new_title: updates["title"] = new_title
                    if new_desc: updates["description"] = new_desc
                    if new_p: updates["priority"] = new_p
                    
                    if new_due.lower() == "clear":
                        updates["due_date"] = None
                    elif new_due:
                        updates["due_date"] = new_due
                        
                    if new_tags_str:
                        updates["tags"] = [t.strip() for t in new_tags_str.split(",") if t.strip()]
                        
                    try:
                        if updates:
                            changed = manager.update_task(task.id, **updates)
                            if changed:
                                storage.save(manager.to_list_of_dicts())
                                print(colorize("\nTask details successfully updated!", Colors.GREEN))
                            else:
                                print(colorize("\nNo changes made.", Colors.YELLOW))
                        else:
                            print(colorize("\nNo updates entered.", Colors.YELLOW))
                    except ValueError as e:
                        print(colorize(f"\nUpdate failed: {e}", Colors.RED))
                    
                    wait_for_enter()
                    
                elif sub_choice == "d":
                    confirm = input(colorize(f"Are you sure you want to delete this task? (y/N): ", Colors.BOLD + Colors.RED)).strip().lower()
                    if confirm == "y":
                        manager.delete_task(task.id)
                        storage.save(manager.to_list_of_dicts())
                        print(colorize("Task deleted successfully.", Colors.GREEN))
                        wait_for_enter()
                        break
                    else:
                        print(colorize("Deletion cancelled.", Colors.YELLOW))
                        wait_for_enter()
                        
                elif sub_choice == "b":
                    break

        elif choice == "f":
            # Filter & Sort Options Menu
            clear_screen()
            print(colorize("--- FILTER & SORT CONFIGURATION ---", Colors.BOLD + Colors.CYAN))
            
            filter_opts = {
                "1": "Set Status Filter",
                "2": "Set Priority Filter",
                "3": "Set Tag Filter",
                "4": "Text Search",
                "5": "Set Sorting Order",
                "6": "Reset All Filters & Sorts",
                "7": "Back to List"
            }
            
            f_choice = prompt_choice(filter_opts, "Select Action")
            
            if f_choice == "1":
                print("\nChoose Status Filter:")
                opts = {"1": "Pending", "2": "In Progress", "3": "Completed", "4": "Clear Filter"}
                opt_c = prompt_choice(opts, "Status")
                status_filter = {"1": "pending", "2": "in-progress", "3": "completed", "4": None}[opt_c]
                
            elif f_choice == "2":
                print("\nChoose Priority Filter:")
                opts = {"1": "Low", "2": "Medium", "3": "High", "4": "Clear Filter"}
                opt_c = prompt_choice(opts, "Priority")
                priority_filter = {"1": "low", "2": "medium", "3": "high", "4": None}[opt_c]
                
            elif f_choice == "3":
                tag = input("\nEnter Tag to filter by (or blank to clear): ").strip()
                tag_filter = tag if tag else None
                
            elif f_choice == "4":
                query = input("\nEnter text search pattern (or blank to clear): ").strip()
                search_query = query if query else None
                
            elif f_choice == "5":
                print("\nChoose Sort Criteria:")
                opts = {"1": "Due Date", "2": "Priority", "3": "Date Created", "4": "Date Updated", "5": "Status", "6": "Default (ID)"}
                opt_c = prompt_choice(opts, "Sort Order")
                sort_by = {"1": "due", "2": "priority", "3": "created", "4": "updated", "5": "status", "6": None}[opt_c]
                
            elif f_choice == "6":
                status_filter = None
                priority_filter = None
                tag_filter = None
                sort_by = None
                search_query = None
                print(colorize("\nAll filters and sorting reset to default.", Colors.GREEN))
                wait_for_enter()

        elif choice == "s":
            # Statistics
            clear_screen()
            stats = manager.get_stats()
            print(ui.render_stats_dashboard(stats))
            wait_for_enter()

        elif choice == "c":
            # Clear Completed
            completed_count = sum(1 for t in manager.tasks.values() if t.status == "completed")
            if completed_count == 0:
                print(colorize("No completed tasks to clear.", Colors.YELLOW))
                wait_for_enter()
                continue
                
            confirm = input(colorize(f"Clear all {completed_count} completed tasks? (y/N): ", Colors.BOLD + Colors.YELLOW)).strip().lower()
            if confirm == "y":
                count = manager.clear_completed()
                storage.save(manager.to_list_of_dicts())
                print(colorize(f"Successfully cleared {count} completed tasks.", Colors.GREEN))
            else:
                print(colorize("Action cancelled.", Colors.YELLOW))
            wait_for_enter()

        elif choice == "x":
            # Exit
            print(colorize("\nGoodbye!", Colors.BOLD + Colors.GREEN))
            break
