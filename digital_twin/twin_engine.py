from digital_twin.patient_model import PatientProfile, PatientModel
from digital_twin.synchronization import Synchronizer
from monitoring.vitals_generator import VitalsGenerator
from monitoring.health_analyzer import analyze
from monitoring.alert_manager import AlertManager


class TwinEngine:
    """Runs the full loop: generate -> sync twin -> analyze -> alert."""

    def __init__(self, profile, scenario="normal", seed=None):
        self.twin = PatientModel(profile)
        self.generator = VitalsGenerator(scenario=scenario, seed=seed)
        self.sync = Synchronizer(self.twin, self.generator)
        self.alerts = AlertManager()

    def set_scenario(self, scenario):
        self.generator.set_scenario(scenario)

    def step(self):
        """Advance the system by one reading. Returns what happened."""
        reading = self.sync.sync()

        if reading is None:  # sensor offline: the twin keeps its last known state
            return {"synced": False, "status": self.twin.status,
                    "findings": [], "events": []}

        result = analyze(self.twin)
        events = self.alerts.process(result, reading["timestamp"])
        return {"synced": True, "status": result["status"],
                "findings": result["findings"], "events": events}


if __name__ == "__main__":
    profile = PatientProfile("P001", "Rahul Sharma", 45, "Male", "Hypertension")
    engine = TwinEngine(profile, seed=42)

    for i in range(1, 41):
        if i == 6:
            print("--- fever begins ---")
            engine.set_scenario("fever")
        if i == 26:
            print("--- sensor goes OFFLINE ---")
            engine.sync.connected = False
        if i == 29:
            print("--- sensor back ONLINE ---")
            engine.sync.connected = True

        out = engine.step()
        s = engine.twin.state
        if out["synced"]:
            print(f"{i:02d} {out['status']:8s} HR={s['heart_rate']:5.1f} Temp={s['temperature']:4.1f}")
        else:
            print(f"{i:02d} NO DATA   (twin holds last state: Temp={s['temperature']})")
        for e in out["events"]:
            print(f"      {e['event'].upper():10s} [{e['severity']}] {e['message']}")

    print("\nTotal syncs:", engine.sync.sync_count)
    print("Open alerts:", len(engine.alerts.get_active()))