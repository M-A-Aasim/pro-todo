import os
import unittest
import tempfile
import datetime
from models import Task, TaskManager
from storage import JSONStorage

class TestTask(unittest.TestCase):
    def test_task_creation_valid(self):
        t = Task(
            id=1,
            title="Test Task",
            description="Just a test",
            status="pending",
            priority="high",
            due_date="2026-12-31",
            tags=["work", "Code"]
        )
        self.assertEqual(t.id, 1)
        self.assertEqual(t.title, "Test Task")
        self.assertEqual(t.description, "Just a test")
        self.assertEqual(t.status, "pending")
        self.assertEqual(t.priority, "high")
        self.assertEqual(t.due_date, "2026-12-31")
        self.assertEqual(t.tags, ["work", "code"])  # tags should be lowercased
        self.assertIsNotNone(t.created_at)
        self.assertIsNotNone(t.updated_at)

    def test_task_creation_invalid_status(self):
        with self.assertRaises(ValueError):
            Task(id=1, title="Test", status="invalid_status")

    def test_task_creation_invalid_priority(self):
        with self.assertRaises(ValueError):
            Task(id=1, title="Test", priority="critical")

    def test_task_creation_invalid_due_date_format(self):
        with self.assertRaises(ValueError):
            Task(id=1, title="Test", due_date="31-12-2026")
            
    def test_task_creation_invalid_due_date_value(self):
        with self.assertRaises(ValueError):
            Task(id=1, title="Test", due_date="2026-02-30") # Invalid calendar date

    def test_task_update(self):
        t = Task(id=1, title="Initial Title", priority="medium")
        created_time = t.created_at
        
        # Make a valid change
        changed = t.update(title="New Title", priority="high")
        self.assertTrue(changed)
        self.assertEqual(t.title, "New Title")
        self.assertEqual(t.priority, "high")
        self.assertNotEqual(t.updated_at, created_time)

        # Make a no-op change
        changed = t.update(title="New Title")
        self.assertFalse(changed)

    def test_task_serialization(self):
        t = Task(id=5, title="Serialize", tags=["Tag1"])
        d = t.to_dict()
        self.assertEqual(d["id"], 5)
        self.assertEqual(d["title"], "Serialize")
        self.assertEqual(d["tags"], ["tag1"])

        t2 = Task.from_dict(d)
        self.assertEqual(t2.id, 5)
        self.assertEqual(t2.title, "Serialize")
        self.assertEqual(t2.tags, ["tag1"])


class TestTaskManager(unittest.TestCase):
    def setUp(self):
        self.manager = TaskManager()

    def test_add_task(self):
        t = self.manager.add_task(title="Sample Task", description="Sample desc", priority="high")
        self.assertEqual(t.id, 1)
        self.assertEqual(self.manager.next_id, 2)
        self.assertEqual(len(self.manager.tasks), 1)

        t2 = self.manager.add_task(title="Second Task")
        self.assertEqual(t2.id, 2)
        self.assertEqual(len(self.manager.tasks), 2)

    def test_add_task_empty_title(self):
        with self.assertRaises(ValueError):
            self.manager.add_task(title="   ")

    def test_update_task(self):
        t = self.manager.add_task(title="Original")
        self.manager.update_task(t.id, title="Updated", status="in-progress")
        self.assertEqual(t.title, "Updated")
        self.assertEqual(t.status, "in-progress")

        with self.assertRaises(KeyError):
            self.manager.update_task(99, title="Non-existent")

    def test_delete_task(self):
        t = self.manager.add_task(title="To Delete")
        deleted = self.manager.delete_task(t.id)
        self.assertEqual(deleted.id, t.id)
        self.assertEqual(len(self.manager.tasks), 0)

        with self.assertRaises(KeyError):
            self.manager.delete_task(t.id)

    def test_list_tasks_filtering(self):
        self.manager.add_task(title="Task A", priority="high", tags=["work"])
        self.manager.add_task(title="Task B", priority="low", tags=["personal"])
        t_c = self.manager.add_task(title="Task C", priority="high", tags=["work"])
        self.manager.update_task(t_c.id, status="completed")

        # Filter by status
        completed = self.manager.list_tasks(status="completed")
        self.assertEqual(len(completed), 1)
        self.assertEqual(completed[0].title, "Task C")

        # Filter by priority
        high_pri = self.manager.list_tasks(priority="high")
        self.assertEqual(len(high_pri), 2)

        # Filter by tag
        work_tagged = self.manager.list_tasks(tag="work")
        self.assertEqual(len(work_tagged), 2)

        # Search query
        search_b = self.manager.list_tasks(search="task b")
        self.assertEqual(len(search_b), 1)
        self.assertEqual(search_b[0].title, "Task B")

    def test_list_tasks_sorting(self):
        self.manager.add_task(title="A", due_date="2026-05-10", priority="low")
        self.manager.add_task(title="B", due_date="2026-05-01", priority="high")
        self.manager.add_task(title="C", priority="medium")  # No due date

        # Sort by due date (None at the end)
        sorted_due = self.manager.list_tasks(sort_by="due")
        self.assertEqual(sorted_due[0].title, "B")
        self.assertEqual(sorted_due[1].title, "A")
        self.assertEqual(sorted_due[2].title, "C")

        # Sort by priority (high -> medium -> low)
        sorted_pri = self.manager.list_tasks(sort_by="priority")
        self.assertEqual(sorted_pri[0].title, "B")
        self.assertEqual(sorted_pri[1].title, "C")
        self.assertEqual(sorted_pri[2].title, "A")

    def test_get_stats(self):
        # Empty manager stats
        self.assertEqual(self.manager.get_stats()["total"], 0)

        # Add items
        t1 = self.manager.add_task(title="T1", due_date="2026-01-01") # Overdue
        t2 = self.manager.add_task(title="T2", due_date="2027-01-01") # Future
        t3 = self.manager.add_task(title="T3")
        
        self.manager.update_task(t1.id, status="in-progress")
        self.manager.update_task(t3.id, status="completed")

        stats = self.manager.get_stats()
        self.assertEqual(stats["total"], 3)
        self.assertEqual(stats["pending"], 1) # t2
        self.assertEqual(stats["in_progress"], 1) # t1
        self.assertEqual(stats["completed"], 1) # t3
        self.assertEqual(stats["completion_rate"], 33.3)
        
        # Overdue should count tasks with due date < today and not completed.
        # Since today in testing depends on execution date, t1 (2026-01-01) is in past relative to 2026-07-15
        # We check that it tracks positive overdue count.
        self.assertEqual(stats["overdue"], 1) 

    def test_clear_completed(self):
        t1 = self.manager.add_task("T1")
        t2 = self.manager.add_task("T2")
        self.manager.update_task(t1.id, status="completed")

        count = self.manager.clear_completed()
        self.assertEqual(count, 1)
        self.assertEqual(len(self.manager.tasks), 1)
        self.assertNotIn(t1.id, self.manager.tasks)
        self.assertIn(t2.id, self.manager.tasks)


class TestJSONStorage(unittest.TestCase):
    def setUp(self):
        # Create temp file path
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_filepath = os.path.join(self.temp_dir.name, "todo_test.json")
        self.storage = JSONStorage(self.temp_filepath)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_load_non_existent_file(self):
        self.assertEqual(self.storage.load(), [])

    def test_save_and_load(self):
        test_data = [
            {"id": 1, "title": "Buy groceries", "status": "pending", "priority": "medium", "tags": []},
            {"id": 2, "title": "Write unit tests", "status": "in-progress", "priority": "high", "tags": ["code"]}
        ]
        self.storage.save(test_data)
        
        # Read back
        loaded_data = self.storage.load()
        self.assertEqual(len(loaded_data), 2)
        self.assertEqual(loaded_data[0]["title"], "Buy groceries")
        self.assertEqual(loaded_data[1]["tags"], ["code"])

if __name__ == "__main__":
    unittest.main()
