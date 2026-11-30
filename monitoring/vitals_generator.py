from datetime import datetime
import numpy as np


class VitalsGenerator:
    """Simulates a patient's vital signs using a gradual random drift."""

    # Healthy resting values the patient returns toward
    BASELINE = {
        "heart_rate": 75.0,      # BPM
        "temperature": 36.8,     # °C
        "spo2": 98.0,            # %
        "systolic_bp": 120.0,    # mmHg
        "diastolic_bp": 80.0,    # mmHg
        "respiratory_rate": 16.0 # breaths/min
    }

    # How far each condition pushes the vitals away from baseline
    SCENARIOS = {
        "normal": {},
        "fever": {"temperature": 2.2, "heart_rate": 20, "respiratory_rate": 4},
        "hypoxia": {"spo2": -9, "respiratory_rate": 8, "heart_rate": 18},
        "cardiac_stress": {"heart_rate": 55, "systolic_bp": 35, "diastolic_bp": 15},
    }

    # Allowed physical limits so values never become impossible
    LIMITS = {
        "heart_rate": (30, 200),
        "temperature": (34.0, 42.0),
        "spo2": (70, 100),
        "systolic_bp": (70, 220),
        "diastolic_bp": (40, 130),
        "respiratory_rate": (6, 40),
    }

    # Random noise strength per reading
    NOISE = {
        "heart_rate": 1.5,
        "temperature": 0.03,
        "spo2": 0.3,
        "systolic_bp": 1.5,
        "diastolic_bp": 1.0,
        "respiratory_rate": 0.4,
    }

    def __init__(self, scenario="normal", seed=None):
        self.rng = np.random.default_rng(seed)
        self.scenario = scenario
        self.current = dict(self.BASELINE)

    def set_scenario(self, scenario):
        if scenario not in self.SCENARIOS:
            raise ValueError(f"Unknown scenario: {scenario}")
        self.scenario = scenario

    def next_reading(self):
        """Move each vital a small step toward its target and return a reading."""
        offsets = self.SCENARIOS[self.scenario]

        for name, baseline in self.BASELINE.items():
            target = baseline + offsets.get(name, 0)
            # Move 15% of the way to the target, plus random noise
            step = 0.15 * (target - self.current[name])
            noise = self.rng.normal(0, self.NOISE[name])
            low, high = self.LIMITS[name]
            self.current[name] = float(np.clip(self.current[name] + step + noise, low, high))

        reading = {k: round(v, 1) for k, v in self.current.items()}
        reading["timestamp"] = datetime.now().isoformat(timespec="seconds")
        reading["scenario"] = self.scenario
        return reading


if __name__ == "__main__":
    gen = VitalsGenerator(scenario="normal", seed=42)
    for _ in range(3):
        print(gen.next_reading())

    print("--- switching to hypoxia ---")
    gen.set_scenario("hypoxia")
    for _ in range(10):
        print(gen.next_reading())