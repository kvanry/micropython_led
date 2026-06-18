import json
import os
import asyncio


class SettingsService(dict):
    def __init__(self, settings_file='settings.json'):
        super().__init__()
        self.settings_file = settings_file
        self._load()
        self._save_lock = asyncio.Lock()

    def _load(self):
        try:
            if self.settings_file in os.listdir():
                with open(self.settings_file, 'r') as f:
                    content = f.read()
                    if content:
                        data = json.loads(content)
                        if isinstance(data, dict):
                            self.update(data)
        except (OSError, ValueError) as e:
            print(f"Error loading settings: {e}")
            # If file is invalid, start with empty dict
            pass

    async def save(self):
        """Asynchronously save the current dictionary to the settings file."""
        async with self._save_lock:
            try:
                # In MicroPython, we usually don't have a true async file IO 
                # that's better than standard open in an async environment
                # unless we use a thread pool (not always available).
                # But we can at least make the call async to fit the interface.
                with open(self.settings_file, 'w') as f:
                    json.dump(self, f)
            except OSError as e:
                print(f"Error saving settings: {e}")

    def set(self, key, value):
        """
        Save a simple value or a dictionary/object that can be serialized to JSON.
        Note: This updates the internal dict but DOES NOT save to disk.
        Call await save() to persist changes.
        """
        if value is None:
            self.delete(key)
            return

        if hasattr(value, 'to_dict'):
            self[key] = value.to_dict()
        elif hasattr(value, '__dict__'):
            self[key] = value.__dict__
        else:
            self[key] = value

    def get_object(self, key, default=None, cls=None):
        """Retrieve a value. If cls is provided, attempt to instantiate it with the saved dictionary."""
        data = super().get(key)
        if data is None:
            return default

        if cls and isinstance(data, dict):
            return cls(**data)
        return data

    def get(self, key, default=None, cls=None):
        """
        Backward compatibility for the old get method.
        If cls is provided, it behaves like get_object.
        """
        if cls:
            return self.get_object(key, default, cls)
        return super().get(key, default)

    def delete(self, key):
        if key in self:
            del self[key]
