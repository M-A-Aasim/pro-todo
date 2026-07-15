import json
import os
import tempfile

class JSONStorage:
    def __init__(self, filepath: str):
        self.filepath = os.path.abspath(filepath)
        self.directory = os.path.dirname(self.filepath)

    def load(self) -> list:
        """Load tasks list from JSON file. Returns empty list if file doesn't exist."""
        if not os.path.exists(self.filepath):
            return []

        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, list):
                    # If file has some other JSON format, handle it gracefully
                    return []
                return data
        except (json.JSONDecodeError, IOError) as e:
            # Return empty list and optionally log error (or let caller handle)
            print(f"Warning: Failed to load storage file ({e}). Starting with empty task list.")
            return []

    def save(self, data: list):
        """Save tasks list to JSON file atomically."""
        # Ensure directories exist
        if self.directory and not os.path.exists(self.directory):
            os.makedirs(self.directory, exist_ok=True)

        # Write to temporary file first, then atomically rename to avoid corruption
        temp_fd, temp_path = tempfile.mkstemp(dir=self.directory, prefix="todo_", suffix=".json.tmp")
        try:
            with os.fdopen(temp_fd, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())  # force write to disk
            
            # Replace original file with the new complete temporary file
            # On Windows, os.replace replaces the file if it exists, unlike os.rename
            os.replace(temp_path, self.filepath)
        except Exception as e:
            # Clean up the temp file if anything fails
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass
            raise IOError(f"Failed to write task database: {e}")
