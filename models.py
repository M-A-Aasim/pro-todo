import datetime
import re

class Task:
    VALID_STATUSES = {"pending", "in-progress", "completed"}
    VALID_PRIORITIES = {"low", "medium", "high"}

    def __init__(
        self,
        id: int,
        title: str,
        description: str = "",
        status: str = "pending",
        priority: str = "medium",
        due_date: str = None,
        tags: list = None,
        created_at: str = None,
        updated_at: str = None
    ):
        self.id = id
        self.title = title.strip()
        self.description = (description or "").strip()
        
        # Validations and standardizations
        self.status = self._validate_status(status)
        self.priority = self._validate_priority(priority)
        self.due_date = self._validate_due_date(due_date)
        self.tags = [tag.strip().lower() for tag in (tags or []) if tag.strip()]
        
        now_str = datetime.datetime.now().isoformat()
        self.created_at = created_at or now_str
        self.updated_at = updated_at or now_str

    @staticmethod
    def _validate_status(status: str) -> str:
        s = str(status).strip().lower()
        if s not in Task.VALID_STATUSES:
            raise ValueError(f"Invalid status: '{status}'. Must be one of {Task.VALID_STATUSES}")
        return s

    @staticmethod
    def _validate_priority(priority: str) -> str:
        p = str(priority).strip().lower()
        if p not in Task.VALID_PRIORITIES:
            raise ValueError(f"Invalid priority: '{priority}'. Must be one of {Task.VALID_PRIORITIES}")
        return p

    @staticmethod
    def _validate_due_date(due_date: str) -> str:
        if not due_date:
            return None
        d = str(due_date).strip()
        # Expect YYYY-MM-DD
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", d):
            raise ValueError(f"Invalid due date format: '{due_date}'. Must be YYYY-MM-DD")
        try:
            datetime.datetime.strptime(d, "%Y-%m-%d")
        except ValueError:
            raise ValueError(f"Invalid date value: '{due_date}'. Must be a valid calendar date")
        return d

    def update(self, **kwargs):
        """Update task properties and update the updated_at timestamp."""
        has_changes = False
        
        if "title" in kwargs:
            title = kwargs["title"].strip()
            if not title:
                raise ValueError("Title cannot be empty")
            if self.title != title:
                self.title = title
                has_changes = True

        if "description" in kwargs:
            desc = (kwargs["description"] or "").strip()
            if self.description != desc:
                self.description = desc
                has_changes = True

        if "status" in kwargs:
            new_status = self._validate_status(kwargs["status"])
            if self.status != new_status:
                self.status = new_status
                has_changes = True

        if "priority" in kwargs:
            new_priority = self._validate_priority(kwargs["priority"])
            if self.priority != new_priority:
                self.priority = new_priority
                has_changes = True

        if "due_date" in kwargs:
            new_due = self._validate_due_date(kwargs["due_date"])
            if self.due_date != new_due:
                self.due_date = new_due
                has_changes = True

        if "tags" in kwargs:
            new_tags = [tag.strip().lower() for tag in (kwargs["tags"] or []) if tag.strip()]
            if sorted(self.tags) != sorted(new_tags):
                self.tags = new_tags
                has_changes = True

        if has_changes:
            self.updated_at = datetime.datetime.now().isoformat()
        
        return has_changes

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "due_date": self.due_date,
            "tags": self.tags,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        return cls(
            id=data["id"],
            title=data["title"],
            description=data.get("description", ""),
            status=data.get("status", "pending"),
            priority=data.get("priority", "medium"),
            due_date=data.get("due_date"),
            tags=data.get("tags", []),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at")
        )


class TaskManager:
    def __init__(self):
        self.tasks = {}
        self.next_id = 1

    def add_task(
        self,
        title: str,
        description: str = "",
        priority: str = "medium",
        due_date: str = None,
        tags: list = None
    ) -> Task:
        if not title.strip():
            raise ValueError("Task title cannot be empty")
        
        task = Task(
            id=self.next_id,
            title=title,
            description=description,
            status="pending",
            priority=priority,
            due_date=due_date,
            tags=tags
        )
        self.tasks[self.next_id] = task
        self.next_id += 1
        return task

    def get_task(self, task_id: int) -> Task:
        return self.tasks.get(task_id)

    def update_task(self, task_id: int, **kwargs) -> Task:
        task = self.get_task(task_id)
        if not task:
            raise KeyError(f"Task with ID {task_id} not found")
        task.update(**kwargs)
        return task

    def delete_task(self, task_id: int) -> Task:
        if task_id not in self.tasks:
            raise KeyError(f"Task with ID {task_id} not found")
        return self.tasks.pop(task_id)

    def clear_completed(self) -> int:
        to_delete = [tid for tid, task in self.tasks.items() if task.status == "completed"]
        for tid in to_delete:
            self.tasks.pop(tid)
        return len(to_delete)

    def list_tasks(
        self,
        status: str = None,
        priority: str = None,
        tag: str = None,
        search: str = None,
        sort_by: str = None
    ) -> list:
        results = list(self.tasks.values())

        # Filtering
        if status:
            status_lower = status.strip().lower()
            results = [t for t in results if t.status == status_lower]
        
        if priority:
            priority_lower = priority.strip().lower()
            results = [t for t in results if t.priority == priority_lower]
            
        if tag:
            tag_lower = tag.strip().lower()
            results = [t for t in results if tag_lower in t.tags]

        if search:
            search_lower = search.strip().lower()
            results = [
                t for t in results
                if search_lower in t.title.lower() or search_lower in t.description.lower()
            ]

        # Sorting
        if sort_by:
            sort_by = sort_by.strip().lower()
            if sort_by == "due":
                # Put tasks with no due date at the end
                results.sort(key=lambda t: (t.due_date is None, t.due_date or ""))
            elif sort_by == "priority":
                priority_order = {"high": 0, "medium": 1, "low": 2}
                results.sort(key=lambda t: priority_order.get(t.priority, 3))
            elif sort_by == "created":
                results.sort(key=lambda t: t.created_at)
            elif sort_by == "updated":
                results.sort(key=lambda t: t.updated_at)
            elif sort_by == "status":
                status_order = {"in-progress": 0, "pending": 1, "completed": 2}
                results.sort(key=lambda t: status_order.get(t.status, 3))
        else:
            # Default sorting: ID (which correlates to creation order)
            results.sort(key=lambda t: t.id)

        return results

    def get_stats(self) -> dict:
        total = len(self.tasks)
        if total == 0:
            return {
                "total": 0,
                "pending": 0,
                "in_progress": 0,
                "completed": 0,
                "overdue": 0,
                "completion_rate": 0.0
            }

        pending = sum(1 for t in self.tasks.values() if t.status == "pending")
        in_progress = sum(1 for t in self.tasks.values() if t.status == "in-progress")
        completed = sum(1 for t in self.tasks.values() if t.status == "completed")
        
        # Overdue: status != completed and due_date < today
        today_str = datetime.date.today().isoformat()
        overdue = sum(
            1 for t in self.tasks.values()
            if t.status != "completed" and t.due_date and t.due_date < today_str
        )

        return {
            "total": total,
            "pending": pending,
            "in_progress": in_progress,
            "completed": completed,
            "overdue": overdue,
            "completion_rate": round((completed / total) * 100, 1)
        }

    def to_list_of_dicts(self) -> list:
        return [t.to_dict() for t in sorted(self.tasks.values(), key=lambda t: t.id)]

    def load_from_list_of_dicts(self, data: list):
        self.tasks = {}
        max_id = 0
        for item in data:
            task = Task.from_dict(item)
            self.tasks[task.id] = task
            if task.id > max_id:
                max_id = task.id
        self.next_id = max_id + 1
