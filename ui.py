import os
import re
import sys

# Enable ANSI escape sequences and UTF-8 encoding in Windows
if sys.platform == "win32":
    os.system("")
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, IOError):
        pass

class Colors:
    """ANSI color escape sequences."""
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    UNDERLINE = "\033[4m"
    
    # Foreground colors
    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"
    
    # Background colors
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"
    BG_CYAN = "\033[46m"

    @classmethod
    def disable_colors(cls):
        """Disable all colors (set to empty strings)."""
        for attr in dir(cls):
            if not attr.startswith("__") and isinstance(getattr(cls, attr), str):
                setattr(cls, attr, "")

# Automatically disable colors if output is redirected
if not sys.stdout.isatty():
    Colors.disable_colors()

def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from a string to measure its print length."""
    return re.sub(r"\033\[[0-9;]*m", "", str(text))

def colorize(text: str, color_code: str) -> str:
    """Wrap text in an ANSI color code and reset it."""
    if not color_code:
        return text
    return f"{color_code}{text}{Colors.RESET}"

def draw_table(headers: list, rows: list, alignments: list = None) -> str:
    """
    Renders a beautiful Unicode table.
    
    - alignments: list of 'left', 'right', or 'center' for each column.
    """
    if not rows:
        return "No tasks found."

    num_cols = len(headers)
    if alignments is None:
        alignments = ["left"] * num_cols

    # Convert all cell values to strings
    str_rows = [[str(cell) for cell in row] for row in rows]
    str_headers = [str(h) for h in headers]

    # Calculate max width of each column, ignoring ANSI escape characters
    col_widths = [0] * num_cols
    for col_idx in range(num_cols):
        header_len = len(strip_ansi(str_headers[col_idx]))
        max_cell_len = max([len(strip_ansi(row[col_idx])) for row in str_rows]) if str_rows else 0
        col_widths[col_idx] = max(header_len, max_cell_len)

    # Unicode border characters (Rounded Box Style)
    TL, TR = "╭", "╮"
    BL, BR = "╰", "╯"
    H, V = "─", "│"
    T_JOIN, B_JOIN = "┬", "┴"
    L_JOIN, R_JOIN = "├", "┤"
    CROSS = "┼"

    # Helper to build a horizontal separator line
    def make_border_line(left, middle, right, cross):
        parts = [H * (width + 2) for width in col_widths]
        return left + cross.join(parts) + right

    lines = []

    # Top border
    lines.append(make_border_line(TL, H, TR, T_JOIN))

    # Headers line
    header_cells = []
    for idx, header in enumerate(str_headers):
        width = col_widths[idx]
        raw_len = len(strip_ansi(header))
        padding = width - raw_len
        
        # Stylize header bold
        styled_header = colorize(header, Colors.BOLD + Colors.CYAN)
        
        if alignments[idx] == "right":
            header_cells.append(" " + " " * padding + styled_header + " ")
        elif alignments[idx] == "center":
            left_pad = padding // 2
            right_pad = padding - left_pad
            header_cells.append(" " + " " * left_pad + styled_header + " " * right_pad + " ")
        else:
            header_cells.append(" " + styled_header + " " * padding + " ")
            
    lines.append(V + V.join(header_cells) + V)

    # Header separator
    lines.append(make_border_line(L_JOIN, H, R_JOIN, CROSS))

    # Data rows
    for row in str_rows:
        row_cells = []
        for idx, cell in enumerate(row):
            width = col_widths[idx]
            raw_len = len(strip_ansi(cell))
            padding = width - raw_len
            
            if alignments[idx] == "right":
                row_cells.append(" " + " " * padding + cell + " ")
            elif alignments[idx] == "center":
                left_pad = padding // 2
                right_pad = padding - left_pad
                row_cells.append(" " + " " * left_pad + cell + " " * right_pad + " ")
            else:
                row_cells.append(" " + cell + " " * padding + " ")
        lines.append(V + V.join(row_cells) + V)

    # Bottom border
    lines.append(make_border_line(BL, H, BR, B_JOIN))

    return "\n".join(lines)

def format_status(status: str) -> str:
    """Format status badge with colors and icons."""
    if status == "completed":
        return colorize(" ✔ Done ", Colors.BOLD + Colors.GREEN)
    elif status == "in-progress":
        return colorize(" ➔ Run  ", Colors.BOLD + Colors.BLUE)
    else:  # pending
        return colorize(" ⌛ Wait ", Colors.DIM + Colors.YELLOW)

def format_priority(priority: str) -> str:
    """Format priority level with colors."""
    if priority == "high":
        return colorize(" HIGH ", Colors.BOLD + Colors.BG_RED + Colors.WHITE)
    elif priority == "medium":
        return colorize(" MEDIUM ", Colors.BOLD + Colors.YELLOW)
    else:  # low
        return colorize(" LOW ", Colors.DIM + Colors.GREEN)

def render_tasks_to_table(tasks: list) -> str:
    """Convert a list of tasks into a formatted table string."""
    if not tasks:
        return colorize("No tasks to display.", Colors.DIM)
        
    headers = ["ID", "Status", "Title", "Priority", "Due Date", "Tags"]
    rows = []
    
    for task in tasks:
        due = task.due_date if task.due_date else "-"
        tags = ", ".join(task.tags) if task.tags else "-"
        
        # Colorize title if completed
        title_str = task.title
        if task.status == "completed":
            title_str = colorize(title_str, Colors.DIM + Colors.UNDERLINE)
        
        rows.append([
            colorize(f"{task.id:02d}", Colors.BOLD),
            format_status(task.status),
            title_str,
            format_priority(task.priority),
            due,
            colorize(tags, Colors.CYAN)
        ])
        
    alignments = ["right", "center", "left", "center", "center", "left"]
    return draw_table(headers, rows, alignments)

def render_task_card(task) -> str:
    """Render details of a single task in a beautiful card layout."""
    card = []
    card.append(colorize("┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓", Colors.CYAN))
    card.append(f"┃ {colorize('TASK DETAILS', Colors.BOLD + Colors.CYAN):<78} ┃")
    card.append(colorize("┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫", Colors.CYAN))
    
    # ID & Title
    id_str = colorize(f"#{task.id:02d}", Colors.BOLD + Colors.YELLOW)
    title_str = colorize(task.title, Colors.BOLD)
    card.append(f"┃ {id_str} : {title_str:<62} ┃")
    card.append(colorize("┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫", Colors.CYAN))
    
    # Status & Priority
    status_lbl = "Status: " + format_status(task.status)
    priority_lbl = "Priority: " + format_priority(task.priority)
    
    # Clean padding calculations because ANSI characters break simple formatting length
    status_strip_len = len(strip_ansi(status_lbl))
    priority_strip_len = len(strip_ansi(priority_lbl))
    
    spacing = 67 - status_strip_len - priority_strip_len
    card.append(f"┃  {status_lbl}{' ' * spacing}{priority_lbl}  ┃")
    
    # Due Date & Tags
    due_str = task.due_date if task.due_date else "None"
    due_lbl = f"Due Date: {colorize(due_str, Colors.BOLD)}"
    tags_str = ", ".join(task.tags) if task.tags else "None"
    tags_lbl = f"Tags: {colorize(tags_str, Colors.CYAN)}"
    
    due_strip_len = len(strip_ansi(due_lbl))
    tags_strip_len = len(strip_ansi(tags_lbl))
    
    spacing = 67 - due_strip_len - tags_strip_len
    card.append(f"┃  {due_lbl}{' ' * spacing}{tags_lbl}  ┃")
    
    card.append(colorize("┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫", Colors.CYAN))
    
    # Description
    desc_label = colorize("Description:", Colors.DIM)
    card.append(f"┃  {desc_label:<78} ┃")
    
    description = task.description or "No description provided."
    # Wrap text to 65 chars
    wrapped_lines = []
    words = description.split()
    current_line = []
    current_len = 0
    for word in words:
        if current_len + len(word) + 1 > 63:
            wrapped_lines.append(" ".join(current_line))
            current_line = [word]
            current_len = len(word)
        else:
            current_line.append(word)
            current_len += len(word) + 1
    if current_line:
        wrapped_lines.append(" ".join(current_line))
        
    for line in wrapped_lines:
        card.append(f"┃    {line:<63}    ┃")
        
    card.append(colorize("┣━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┫", Colors.CYAN))
    
    # Timestamps
    created = task.created_at[:19].replace("T", " ")
    updated = task.updated_at[:19].replace("T", " ")
    timestamps = colorize(f"Created: {created} | Updated: {updated}", Colors.DIM)
    timestamps_strip_len = len(strip_ansi(timestamps))
    padding = (67 - timestamps_strip_len) // 2
    right_padding = 67 - timestamps_strip_len - padding
    
    card.append(f"┃  {' ' * padding}{timestamps}{' ' * right_padding}  ┃")
    card.append(colorize("┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛", Colors.CYAN))
    
    return "\n".join(card)

def render_stats_dashboard(stats: dict) -> str:
    """Render a beautiful visual metrics panel with a progress bar."""
    total = stats["total"]
    if total == 0:
        return colorize("No tasks tracked yet. Add some tasks first!", Colors.DIM)

    completed = stats["completed"]
    pending = stats["pending"]
    in_progress = stats["in_progress"]
    overdue = stats["overdue"]
    rate = stats["completion_rate"]

    # Generate progress bar
    bar_width = 30
    filled_width = int(round((rate / 100) * bar_width))
    bar = colorize("█" * filled_width, Colors.GREEN) + colorize("░" * (bar_width - filled_width), Colors.DIM)

    dashboard = []
    dashboard.append(colorize("┌──────────────────────────────────────────────┐", Colors.YELLOW))
    dashboard.append(f"│  {colorize('TASK METRICS & STATISTICS', Colors.BOLD + Colors.YELLOW):<52} │")
    dashboard.append(colorize("├──────────────────────────────────────────────┤", Colors.YELLOW))
    
    # Core Counts
    total_lbl = f"Total Tasks: {colorize(str(total), Colors.BOLD)}"
    rate_lbl = f"Completion Rate: {colorize(f'{rate}%', Colors.BOLD + Colors.GREEN)}"
    
    tot_len = len(strip_ansi(total_lbl))
    rat_len = len(strip_ansi(rate_lbl))
    spacing = 42 - tot_len - rat_len
    dashboard.append(f"│  {total_lbl}{' ' * spacing}{rate_lbl}  │")
    
    # Progress Bar line
    bar_lbl = f"Progress: [{bar}]"
    bar_lbl_strip_len = len(strip_ansi(bar_lbl))
    spacing = 42 - bar_lbl_strip_len
    dashboard.append(f"│  {bar_lbl}{' ' * spacing}  │")
    
    dashboard.append(colorize("├──────────────────────────────────────────────┤", Colors.YELLOW))
    
    # Breakdown
    pending_lbl = colorize("⌛ Pending", Colors.YELLOW) + f": {pending}"
    in_progress_lbl = colorize("➔ In Progress", Colors.BLUE) + f": {in_progress}"
    completed_lbl = colorize("✔ Completed", Colors.GREEN) + f": {completed}"
    
    # Overdue formatting - highlight if there are overdue items
    if overdue > 0:
        overdue_lbl = colorize(f"⚠ Overdue: {overdue}", Colors.BOLD + Colors.RED)
    else:
        overdue_lbl = colorize("⚠ Overdue: 0", Colors.DIM)
        
    dashboard.append(f"│  {pending_lbl:<29}  {in_progress_lbl:<29} │")
    dashboard.append(f"│  {completed_lbl:<29}  {overdue_lbl:<29} │")
    dashboard.append(colorize("└──────────────────────────────────────────────┘", Colors.YELLOW))

    return "\n".join(dashboard)
