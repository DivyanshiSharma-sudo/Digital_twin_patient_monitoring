from datetime import datetime
import pandas as pd

SEVERITY_RANK = {"normal": 0, "warning": 1, "critical": 2}


class AlertManager:
    """Turns repeated analyzer findings into single alerts and keeps a history log."""

    def __init__(self, max_history=500, clear_after=3):
        self.active = {}          # (vital, kind) -> currently open alert
        self.history = []         # every event: raised / escalated / resolved
        self.max_history = max_history
        self.clear_after = clear_after
        self._clear_count = {}
        self._lower_count = {}
        self._counter = 0

    def process(self, result, timestamp=None):
        """Compare the analyzer result with open alerts. Returns events from this call."""
        timestamp = timestamp or datetime.now().isoformat(timespec="seconds")
        events = []
        seen = set()

        for f in result["findings"]:
            key = (f["vital"], f["kind"])
            seen.add(key)
            self._clear_count[key] = 0
            existing = self.active.get(key)

            if existing is None:
                events.append(self._open_alert(key, f, timestamp, "raised"))
            elif SEVERITY_RANK[f["severity"]] > SEVERITY_RANK[existing["severity"]]:
                events.append(self._open_alert(key, f, timestamp, "escalated"))
            else:
                # Same or lower severity: only step down after it persists
                existing["value"] = f["value"]
                if f["severity"] == existing["severity"]:
                    existing["message"] = f["message"]
                    self._lower_count[key] = 0
                else:
                    self._lower_count[key] = self._lower_count.get(key, 0) + 1
                    if self._lower_count[key] >= self.clear_after:
                        existing["severity"] = f["severity"]
                        existing["message"] = f["message"]
                        self._lower_count[key] = 0

        # Close alerts only after the problem has stayed away for a few readings
        for key in list(self.active):
            if key not in seen:
                self._clear_count[key] = self._clear_count.get(key, 0) + 1
                if self._clear_count[key] >= self.clear_after:
                    alert = self.active.pop(key)
                    self._clear_count.pop(key, None)
                    self._lower_count.pop(key, None)
                    events.append(self._log(alert, "resolved", timestamp))

        return events

    def _open_alert(self, key, finding, timestamp, event):
        self._counter += 1
        alert = {
            "id": self._counter,
            "vital": finding["vital"],
            "kind": finding["kind"],
            "severity": finding["severity"],
            "value": finding["value"],
            "message": finding["message"],
            "raised_at": timestamp,
        }
        self.active[key] = alert
        self._lower_count[key] = 0
        return self._log(alert, event, timestamp)

    def _log(self, alert, event, timestamp):
        entry = {
            "time": timestamp,
            "event": event,
            "alert_id": alert["id"],
            "severity": alert["severity"],
            "vital": alert["vital"],
            "message": alert["message"],
        }
        self.history.append(entry)
        if len(self.history) > self.max_history:
            self.history.pop(0)
        return entry

    def get_active(self):
        """Open alerts, most severe first."""
        return sorted(
            self.active.values(),
            key=lambda a: SEVERITY_RANK[a["severity"]],
            reverse=True,
        )

    def get_history_df(self):
        return pd.DataFrame(self.history)


if __name__ == "__main__":
    from digital_twin.patient_model import PatientProfile, PatientModel
    from monitoring.vitals_generator import VitalsGenerator
    from monitoring.health_analyzer import analyze

    twin = PatientModel(PatientProfile("P001", "Rahul Sharma", 45, "Male", "Hypertension"))
    gen = VitalsGenerator(scenario="hypoxia", seed=42)
    manager = AlertManager()

    for i in range(1, 61):
        if i == 31:
            print("--- patient recovers ---")
            gen.set_scenario("normal")
        twin.update(gen.next_reading())
        events = manager.process(analyze(twin))
        for e in events:
            print(f"{i:02d} {e['event'].upper():10s} [{e['severity']}] {e['message']}")

    print("\nOpen alerts at the end:", len(manager.get_active()))
    print("Total events logged:", len(manager.history))
