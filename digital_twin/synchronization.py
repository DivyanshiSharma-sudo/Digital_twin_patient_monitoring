from datetime import datetime


class Synchronizer:
    """Keeps the digital twin in sync with its data source (real or simulated)."""

    def __init__(self, twin, source):
        self.twin = twin
        self.source = source
        self.connected = True      # False simulates a sensor going offline
        self.sync_count = 0
        self.last_sync = None

    def sync(self):
        """Pull one reading from the source and update the twin. None if offline."""
        if not self.connected:
            return None
        reading = self.source.next_reading()
        self.twin.update(reading)
        self.sync_count += 1
        self.last_sync = datetime.now()
        return reading

    def seconds_since_sync(self):
        if self.last_sync is None:
            return None
        return (datetime.now() - self.last_sync).total_seconds()

    def is_stale(self, max_age=10):
        """True if the twin has not received data recently."""
        age = self.seconds_since_sync()
        return age is None or age > max_age