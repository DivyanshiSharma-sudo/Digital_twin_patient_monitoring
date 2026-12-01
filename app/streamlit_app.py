cat > streamlit_app.py << 'EOF'
import numpy as np
import streamlit as st
import streamlit.components.v1 as components
import plotly.graph_objects as go
from streamlit_autorefresh import st_autorefresh

from digital_twin.patient_model import PatientProfile
from digital_twin.twin_engine import TwinEngine
from digital_twin.predictor import forecast, health_score, time_to_critical
from monitoring.health_analyzer import LABELS, classify
from app.avatar import build_avatar, COLORS

st.set_page_config(page_title="Full Body Diagnostics | Digital Twin", page_icon="🫀", layout="wide")

st.markdown("""
<style>
  .stApp{background:radial-gradient(circle at 50% 0%,#0d2b3a 0%,#06141d 60%);color:#d3f3ee}
  header[data-testid="stHeader"]{background:transparent}
  [data-testid="stSidebar"]{background:#081a25;border-right:1px solid #1d4a55}
  h1,h2,h3,h4{color:#e6fffb !important;letter-spacing:.04em}
  .kicker{font-family:ui-monospace,Menlo,monospace;font-size:12px;letter-spacing:.18em;color:#7fe3d6}
  .ptitle{font-family:ui-monospace,Menlo,monospace;font-size:12px;letter-spacing:.16em;
          color:#7fe3d6;border-bottom:1px solid #1d4a55;padding-bottom:6px;margin:6px 0 10px}
  .plac{border:1px solid #1d4a55;border-left:4px solid;background:rgba(10,32,44,.72);
        border-radius:6px;padding:9px 12px;margin-bottom:10px}
  .plac .l{font-size:11px;letter-spacing:.12em;opacity:.65}
  .plac .v{font-size:26px;font-weight:700}
  .plac .u{font-size:12px;font-weight:400;opacity:.7}
  .plac .m{font-size:11px;opacity:.65}
  .chip{color:#06141d;font-size:10px;font-weight:700;padding:2px 8px;border-radius:10px}
  .badge{color:#06141d;padding:12px;border-radius:8px;text-align:center;font-size:20px;font-weight:800}
</style>
""", unsafe_allow_html=True)

VITALS = ["heart_rate", "temperature", "spo2", "systolic_bp", "diastolic_bp", "respiratory_rate"]
FORECAST_STEPS = 10


def ecg_fig(hr, color):
    hr = max(30, min(200, hr))
    t = np.linspace(0, 4, 400)
    p = (t % (60 / hr)) / (60 / hr)
    g = lambda c, w: np.exp(-((p - c) / w) ** 2)
    y = 0.12 * g(.18, .035) - 0.15 * g(.37, .012) + g(.40, .012) - 0.25 * g(.43, .012) + 0.28 * g(.65, .05)
    y = y + np.random.normal(0, 0.012, len(t))
    fig = go.Figure(go.Scatter(x=t, y=y, mode="lines", line=dict(color=color, width=2)))
    fig.update_layout(height=140, margin=dict(l=0, r=0, t=0, b=0), showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      xaxis=dict(visible=False), yaxis=dict(visible=False, range=[-0.5, 1.3]))
    return fig


# ---------- Session state ----------
if "engine" not in st.session_state:
    st.session_state.engine = TwinEngine(PatientProfile("P018", "Rahul Sharma", 45, "Male", "Hypertension"))
    st.session_state.engine.step()

engine = st.session_state.engine
twin = engine.twin

# ---------- Sidebar ----------
st.sidebar.title("Controls")
interval = st.sidebar.slider("Refresh interval (seconds)", 1, 5, 2)

st.sidebar.subheader("Patient scenario")
for label, key in {"Normal": "normal", "Fever": "fever",
                   "Hypoxia": "hypoxia", "Cardiac stress": "cardiac_stress"}.items():
    if st.sidebar.button(label):
        engine.set_scenario(key)

st.sidebar.subheader("Twin options")
connected = st.sidebar.toggle("Sensor online", value=True, key="sensor_online")
paused = st.sidebar.toggle("Pause updates", value=False, key="paused_toggle")
wave = st.sidebar.toggle("Avatar waves 👋", value=False, key="wave_toggle")
if st.sidebar.button("Reset simulation"):
    del st.session_state["engine"]
    st.rerun()

engine.sync.connected = connected
if not paused:
    st_autorefresh(interval=interval * 1000, key="autorefresh")
    engine.step()

status = twin.status
score = health_score(twin.state)
st.sidebar.caption(f"Current scenario: **{engine.generator.scenario}**")

# ---------- Header ----------
p = twin.profile
h1, h2, h3 = st.columns([4, 1.2, 1.2])
with h1:
    st.markdown("<div class='kicker'>CONNECTED HEALTH / DIGITAL TWIN PLATFORM</div>", unsafe_allow_html=True)
    st.title("FULL BODY DIAGNOSTICS")
    st.caption(f"{p.name} | ID {p.patient_id} | {p.age} y | {p.gender} | Condition: {p.condition}")
with h2:
    st.markdown(f"<div class='badge' style='background:{COLORS[status]}'>{status.upper()}</div>",
                unsafe_allow_html=True)
with h3:
    st.markdown(f"<div class='badge' style='background:#0d2b3a;color:{COLORS[status]};"
                f"border:1px solid {COLORS[status]}'>SCORE {score}</div>", unsafe_allow_html=True)

if not connected:
    st.warning("Sensor offline: the twin is showing its last known state.")

# ---------- Three-panel layout ----------
left, mid, right = st.columns([1.15, 1.7, 1.15])

with left:
    st.markdown("<div class='ptitle'>01 / LIVE PHYSIOLOGY</div>", unsafe_allow_html=True)
    hr = twin.state["heart_rate"]
    st.markdown(f"<div style='font-size:44px;font-weight:800;color:{COLORS[classify('heart_rate', hr)]}'>"
                f"{hr} <span style='font-size:16px;opacity:.7'>BPM</span></div>", unsafe_allow_html=True)
    st.plotly_chart(ecg_fig(hr, COLORS[classify("heart_rate", hr)]), key="ecg")
    st.caption("ECG / LEAD II (synthetic, generated from heart rate)")

    pair = st.columns(2)
    for i, vital in enumerate(VITALS):
        label, unit = LABELS[vital]
        value = twin.state[vital]
        sev = classify(vital, value)
        delta = twin.get_change(vital, window=2)
        result = forecast(twin.history, vital, steps=FORECAST_STEPS)
        pred = f"in ~{FORECAST_STEPS * interval}s: {result[0][-1]}" if result else "forecast: warming up"
        pair[i % 2].markdown(
            f"<div class='plac' style='border-left-color:{COLORS[sev]}'>"
            f"<div class='l'>{label.upper()}</div>"
            f"<div class='v'>{value}<span class='u'> {unit}</span></div>"
            f"<span class='chip' style='background:{COLORS[sev]}'>{sev.upper()}</span>"
            f"<div class='m'>change {delta:+} | {pred}</div></div>", unsafe_allow_html=True)

with mid:
    st.markdown("<div class='ptitle'>02 / HUMAN DIGITAL TWIN</div>", unsafe_allow_html=True)
    components.html(build_avatar(twin.state, status, score, online=connected, waving=wave), height=650)

with right:
    st.markdown("<div class='ptitle'>03 / TWIN PREDICTION</div>", unsafe_allow_html=True)
    risks = []
    if connected:
        for v in VITALS:
            t = time_to_critical(twin.history, v, interval)
            if t is not None:
                risks.append(f"{LABELS[v][0]} predicted critical in ~{t} s")
    if risks:
        for r in risks:
            st.warning("🔮 " + r)
    else:
        st.success("No critical risk predicted")

    st.markdown("<div class='ptitle'>04 / ACTIVE ALERTS</div>", unsafe_allow_html=True)
    active = engine.alerts.get_active()
    if not active:
        st.success("No active alerts")
    for a in active:
        box = st.error if a["severity"] == "critical" else st.warning
        box(f"[{a['severity'].upper()}] {a['message']} (since {a['raised_at'][-8:]})")

    st.markdown("<div class='ptitle'>05 / SYNCHRONIZATION</div>", unsafe_allow_html=True)
    s1, s2 = st.columns(2)
    s1.metric("Sync", "Connected" if connected else "Offline")
    s2.metric("Readings synced", engine.sync.sync_count)
    s3, s4 = st.columns(2)
    s3.metric("Last update", (twin.last_updated or "-")[-8:])
    s4.metric("History stored", len(twin.history))

# ---------- Trend + forecast charts ----------
st.markdown("<div class='ptitle'>06 / TRENDS (dashed = forecast)</div>", unsafe_allow_html=True)
df = twin.get_history_df()
if len(df) > 1:
    n = len(df)
    chart_cols = st.columns(3)
    for i, vital in enumerate(VITALS):
        label, unit = LABELS[vital]
        color = COLORS[classify(vital, twin.state[vital])]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=list(range(n)), y=df[vital], mode="lines", line=dict(color=color, width=2)))
        result = forecast(twin.history, vital, steps=FORECAST_STEPS)
        if result:
            fx = list(range(n - 1, n + FORECAST_STEPS))
            fy = [float(df[vital].iloc[-1])] + result[0]
            fig.add_trace(go.Scatter(x=fx, y=fy, mode="lines", line=dict(color=color, width=2, dash="dash")))
        fig.update_layout(title=f"{label} ({unit})", height=220, margin=dict(l=10, r=10, t=40, b=10),
                          showlegend=False, template="plotly_dark",
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          xaxis=dict(showticklabels=False))
        chart_cols[i % 3].plotly_chart(fig, key=f"chart_{vital}")

# ---------- Alert history ----------
st.markdown("<div class='ptitle'>07 / ALERT HISTORY</div>", unsafe_allow_html=True)
hist = engine.alerts.get_history_df()
if hist.empty:
    st.info("No alert events yet")
else:
    st.dataframe(hist.iloc[::-1].head(15), hide_index=True)

st.caption("Synthetic data / educational project only. Alert thresholds are simplified and not for clinical use.")
EOF