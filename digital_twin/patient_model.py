from collections import deque
from dataclasses import dataclass
import pandas as pd

VITAL_NAMES = [
    "heart_rate",
    "temperature",
    "spo2",
    "systolic_bp",
    "diastolic_bp",
    "respiratory_rate",
]


@dataclass
class PatientProfile:
    """Static information about the patient."""
    patient_id: str
    name: str
    age: int
    gender: str
    condition: str = "None"


class PatientModel:
    """The virtual copy of the patient: profile, live state and recent history."""

    def __init__(self, profile, max_history=300):
        self.profile = profile
        self.state = None            # latest vitals (the twin's "current state")
        self.last_updated = None     # timestamp of the latest sync
        self.status = "normal"       # will be set by the health analyzer later
        self.history = deque(maxlen=max_history)  # keeps only the newest readings

    def update(self, reading):
        """Sync the twin with a new reading from the real (or simulated) patient."""
        self.state = {name: reading[name] for name in VITAL_NAMES}
        self.last_updated = reading["timestamp"]
        self.history.append(reading)

    def get_history_df(self):
        """Return the history as a pandas DataFrame (used for charts)."""
        return pd.DataFrame(list(self.history))

    def get_change(self, vital, window=10):
        """How much a vital has changed over the last `window` readings."""
        if len(self.history) < 2:
            return 0.0
        recent = list(self.history)[-window:]
        return round(recent[-1][vital] - recent[0][vital], 1)


if __name__ == "__main__":
    from monitoring.vitals_generator import VitalsGenerator

    profile = PatientProfile("P001", "Rahul Sharma", 45, "Male", "Hypertension")
    twin = PatientModel(profile)
    gen = VitalsGenerator(scenario="hypoxia", seed=42)

    for _ in range(15):
        twin.update(gen.next_reading())

    print("Patient:", twin.profile)
    print("Current state:", twin.state)
    print("Readings stored:", len(twin.history))
    print("SpO2 change over last 10 readings:", twin.get_change("spo2"))
    print(twin.get_history_df().tail(3))