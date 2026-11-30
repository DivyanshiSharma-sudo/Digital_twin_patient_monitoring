SEVERITY_RANK = {"normal": 0, "warning": 1, "critical": 2}

LABELS = {
    "heart_rate": ("Heart rate", "BPM"),
    "temperature": ("Temperature", "°C"),
    "spo2": ("SpO₂", "%"),
    "systolic_bp": ("Systolic BP", "mmHg"),
    "diastolic_bp": ("Diastolic BP", "mmHg"),
    "respiratory_rate": ("Respiratory rate", "breaths/min"),
}

# Outside warn_low..warn_high -> warning. Outside crit_low..crit_high -> critical.
# Readings have 1 decimal, so some limits (e.g. 90.05) make boundary values behave
# exactly like the table: SpO2 of 90.0 counts as critical, 90.1 as warning.
THRESHOLDS = {
    "heart_rate":       {"crit_low": 50,    "warn_low": 60,   "warn_high": 100,   "crit_high": 120},
    "temperature":      {"crit_low": 35.0,  "warn_low": 36.1, "warn_high": 37.5,  "crit_high": 38.9},
    "spo2":             {"crit_low": 90.05, "warn_low": 95,   "warn_high": 100,   "crit_high": 100},
    "systolic_bp":      {"crit_low": 90,    "warn_low": 90,   "warn_high": 129.9, "crit_high": 159.9},
    "diastolic_bp":     {"crit_low": 50,    "warn_low": 60,   "warn_high": 89.9,  "crit_high": 99.9},
    "respiratory_rate": {"crit_low": 10,    "warn_low": 12,   "warn_high": 20,    "crit_high": 24},
}

# Trend rules: (direction, amount) over the last `trend_window` readings
TRENDS = {
    "spo2": ("fall", 2.0),
    "heart_rate": ("rise", 15.0),
    "temperature": ("rise", 0.8),
    "respiratory_rate": ("rise", 5.0),
}


def classify(vital, value):
    """Return 'normal', 'warning' or 'critical' for one vital value."""
    t = THRESHOLDS[vital]
    if value < t["crit_low"] or value > t["crit_high"]:
        return "critical"
    if value < t["warn_low"] or value > t["warn_high"]:
        return "warning"
    return "normal"


def analyze(twin, trend_window=10):
    """Check the twin's current state. Returns overall status and a list of findings."""
    findings = []

    # 1. Threshold checks
    for vital, value in twin.state.items():
        severity = classify(vital, value)
        if severity != "normal":
            label, unit = LABELS[vital]
            findings.append({
                "vital": vital,
                "kind": "threshold",
                "severity": severity,
                "value": value,
                "message": f"{label} is {value} {unit} ({severity})",
            })

    # 2. Trend checks (only once there is enough history)
    if len(twin.history) >= trend_window:
        for vital, (direction, amount) in TRENDS.items():
            change = twin.get_change(vital, trend_window)
            label, unit = LABELS[vital]
            if direction == "fall" and change <= -amount:
                findings.append({
                    "vital": vital,
                    "kind": "trend",
                    "severity": "warning",
                    "value": change,
                    "message": f"{label} fell by {abs(change)} {unit} over the last {trend_window} readings",
                })
            elif direction == "rise" and change >= amount:
                findings.append({
                    "vital": vital,
                    "kind": "trend",
                    "severity": "warning",
                    "value": change,
                    "message": f"{label} rose by {change} {unit} over the last {trend_window} readings",
                })

    status = "normal"
    for f in findings:
        if SEVERITY_RANK[f["severity"]] > SEVERITY_RANK[status]:
            status = f["severity"]

    twin.status = status
    return {"status": status, "findings": findings}


if __name__ == "__main__":
    from digital_twin.patient_model import PatientProfile, PatientModel
    from monitoring.vitals_generator import VitalsGenerator

    twin = PatientModel(PatientProfile("P001", "Rahul Sharma", 45, "Male", "Hypertension"))
    gen = VitalsGenerator(scenario="hypoxia", seed=42)

    for i in range(1, 31):
        twin.update(gen.next_reading())
        result = analyze(twin)
        print(f"{i:02d} SpO2={twin.state['spo2']:5.1f}  status={result['status']}")

    print("\nFindings at the last reading:")
    for f in result["findings"]:
        print(f" - [{f['severity'].upper()}] ({f['kind']}) {f['message']}")