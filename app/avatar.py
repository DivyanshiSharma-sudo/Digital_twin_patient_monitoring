from monitoring.health_analyzer import classify

COLORS = {"normal": "#2ee6c5", "warning": "#ffb020", "critical": "#ff4d4d"}
RANK = {"normal": 0, "warning": 1, "critical": 2}


def worst(severities):
    return max(severities, key=lambda s: RANK[s])


def organ_status(state):
    return {
        "brain": classify("temperature", state["temperature"]),
        "lungs": worst([classify("spo2", state["spo2"]),
                        classify("respiratory_rate", state["respiratory_rate"])]),
        "heart": worst([classify(v, state[v])
                        for v in ("heart_rate", "systolic_bp", "diastolic_bp")]),
    }


def _ribs():
    out = []
    for i in range(7):
        y = 120 + i * 13
        w = 30 + (i if i < 4 else 7 - i) * 4
        out.append(f'<path d="M150,{y} C{150 - w},{y - 8} {150 - w - 8},{y + 6} {150 - w + 2},{y + 22}"/>')
        out.append(f'<path d="M150,{y} C{150 + w},{y - 8} {150 + w + 8},{y + 6} {150 + w - 2},{y + 22}"/>')
    return "".join(out)


def _vertebrae():
    return "".join(f'<rect x="146" y="{100 + i * 11}" width="8" height="8" rx="2"/>' for i in range(18))


TEMPLATE = """
<style>
  html,body{margin:0;background:transparent;color:#cfeee8;font-family:ui-monospace,Menlo,Consolas,monospace}
  .wrap{display:grid;grid-template-columns:150px 1fr 150px;align-items:center;gap:6px;height:640px}
  .col{display:flex;flex-direction:column;gap:14px}
  .card{border:1px solid #1d4a55;border-left:3px solid;background:rgba(10,32,44,.75);padding:8px 10px;border-radius:4px}
  .card small{display:block;font-size:10px;letter-spacing:.14em;opacity:.65;margin-bottom:3px}
  .card b{font-size:17px}
  .card span{display:block;font-size:12px;opacity:.85;margin-top:2px}
  .mid{position:relative;height:640px;text-align:center}
  button{background:rgba(46,230,197,.12);color:#7fe3d6;border:1px solid #2ee6c5;border-radius:4px;
         padding:5px 12px;font-family:inherit;font-size:12px;cursor:pointer;margin-top:2px}
  button:hover{background:rgba(46,230,197,.3)}
  svg{height:600px;width:100%}
  #tip{position:fixed;display:none;background:#06141d;border:1px solid #2ee6c5;padding:6px 10px;
       font-size:12px;border-radius:4px;pointer-events:none;z-index:9}
  .hot{fill:transparent;pointer-events:all;cursor:pointer}
  .breathe{transform-box:view-box;transform-origin:150px 160px;animation:breathe __BREATH__s infinite ease-in-out}
  .beat{transform-box:fill-box;transform-origin:center;animation:beat __BEAT__s infinite ease-in-out}
  .arm{transform-box:view-box;transform-origin:200px 116px}
  .arm.waving{animation:raise .7s ease-out forwards}
  .fore{transform-box:view-box;transform-origin:216px 200px}
  .fore.waving{animation:wave .6s ease-in-out .7s infinite alternate}
  .scan{animation:scan 5s linear infinite}
  .ring{animation:dash 4s linear infinite}
  @keyframes breathe{0%,100%{transform:scale(1)}50%{transform:scale(1.04)}}
  @keyframes beat{0%,100%{transform:scale(1)}15%{transform:scale(1.25)}30%{transform:scale(1)}45%{transform:scale(1.12)}}
  @keyframes raise{to{transform:rotate(-140deg)}}
  @keyframes wave{from{transform:rotate(-22deg)}to{transform:rotate(22deg)}}
  @keyframes scan{from{transform:translateY(0)}to{transform:translateY(590px)}}
  @keyframes dash{to{stroke-dashoffset:-56}}
</style>

<div id="tip"></div>
<div class="wrap">
  <div class="col">
    <div class="card" style="border-left-color:__C_LUNGS__"><small>RESPIRATORY</small>
      <b>SpO&#8322; __SPO2__%</b><span>RR __RR__ /min</span><span>__LUNGS__</span></div>
    <div class="card" style="border-left-color:__C_BRAIN__"><small>NEURAL / THERMAL</small>
      <b>__TEMP__ &deg;C</b><span>__BRAIN__</span></div>
  </div>

  <div class="mid">
    <button onclick="toggleWave()">&#128075; Wave</button>
    <svg viewBox="0 0 300 600" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <filter id="glow"><feGaussianBlur stdDeviation="1.6" result="b"/>
          <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
        <linearGradient id="sg" x1="0" x2="1"><stop offset="0" stop-color="#2ee6c5" stop-opacity="0"/>
          <stop offset=".5" stop-color="#2ee6c5" stop-opacity=".9"/><stop offset="1" stop-color="#2ee6c5" stop-opacity="0"/></linearGradient>
      </defs>

      <ellipse class="ring" cx="150" cy="565" rx="125" ry="17" fill="none" stroke="#2ee6c5" stroke-width="1.5" stroke-dasharray="6 8" opacity=".7"/>
      <ellipse cx="150" cy="565" rx="92" ry="11" fill="none" stroke="#2ee6c5" stroke-width="1" opacity=".35"/>

      <g filter="url(#glow)" fill="none" stroke="#7fe3d6" stroke-linecap="round" stroke-linejoin="round">
        <ellipse cx="150" cy="50" rx="24" ry="28" fill="rgba(127,227,214,.08)" stroke-width="2"/>
        <path d="M132,68 Q150,92 168,68" stroke-width="2"/>
        <circle cx="141" cy="50" r="5" stroke-width="1.5"/><circle cx="159" cy="50" r="5" stroke-width="1.5"/>
        <path d="M150,58 L147,66 L153,66 Z" stroke-width="1"/>
        <g stroke-width="1.5" fill="rgba(127,227,214,.12)">__VERT__</g>
        <path d="M150,108 Q125,102 100,114" stroke-width="3"/>
        <path d="M150,108 Q175,102 200,114" stroke-width="3"/>
        <rect x="147" y="112" width="6" height="62" rx="3" stroke-width="1.5"/>
        <g class="breathe" stroke-width="2">__RIBS__</g>
        <path d="M110,292 C110,325 135,340 150,332 C165,340 190,325 190,292 C175,300 160,300 150,298 C140,300 125,300 110,292 Z"
              stroke-width="2" fill="rgba(127,227,214,.08)"/>
        <line x1="126" y1="325" x2="128" y2="430" stroke-width="7"/><line x1="174" y1="325" x2="172" y2="430" stroke-width="7"/>
        <circle cx="128" cy="433" r="6" stroke-width="2"/><circle cx="172" cy="433" r="6" stroke-width="2"/>
        <line x1="128" y1="440" x2="127" y2="540" stroke-width="5"/><line x1="172" y1="440" x2="173" y2="540" stroke-width="5"/>
        <ellipse cx="120" cy="550" rx="16" ry="6" stroke-width="2"/><ellipse cx="180" cy="550" rx="16" ry="6" stroke-width="2"/>
        <circle cx="100" cy="116" r="6" stroke-width="2"/>
        <line x1="100" y1="116" x2="84" y2="200" stroke-width="6"/>
        <circle cx="84" cy="200" r="5" stroke-width="2"/>
        <line x1="84" y1="200" x2="74" y2="278" stroke-width="4"/>
        <ellipse cx="72" cy="292" rx="7" ry="14" stroke-width="2"/>
        <circle cx="200" cy="116" r="6" stroke-width="2"/>
        <g id="arm" class="arm __WAVE__">
          <line x1="200" y1="116" x2="216" y2="200" stroke-width="6"/>
          <circle cx="216" cy="200" r="5" stroke-width="2"/>
          <g id="fore" class="fore __WAVE__">
            <line x1="216" y1="200" x2="226" y2="278" stroke-width="4"/>
            <ellipse cx="228" cy="292" rx="7" ry="14" stroke-width="2"/>
            <path d="M222,304 L220,318 M228,306 L228,321 M234,304 L236,318" stroke-width="1.5"/>
          </g>
          <rect class="hot" x="196" y="110" width="44" height="205" data-t="Click to wave" data-v="&#128075;" onclick="toggleWave()"/>
        </g>
      </g>

      <ellipse cx="150" cy="40" rx="18" ry="14" fill="__C_BRAIN__" opacity=".4"/>
      <g class="breathe">
        <ellipse cx="130" cy="160" rx="16" ry="30" fill="__C_LUNGS__" opacity=".35"/>
        <ellipse cx="170" cy="160" rx="16" ry="30" fill="__C_LUNGS__" opacity=".35"/>
      </g>
      <g transform="translate(163,170) scale(.6)"><g class="beat">
        <path d="M0,-6 C-4,-16 -20,-12 -20,0 C-20,12 -6,20 0,28 C6,20 20,12 20,0 C20,-12 4,-16 0,-6 Z" fill="__C_HEART__"/>
      </g></g>

      <ellipse class="hot" cx="150" cy="50" rx="26" ry="30" data-t="NEURAL / THERMAL" data-v="Temp __TEMP__ &deg;C &middot; __BRAIN__"/>
      <rect class="hot" x="108" y="122" width="84" height="84" data-t="RESPIRATORY" data-v="SpO2 __SPO2__% &middot; RR __RR__ &middot; __LUNGS__"/>
      <circle class="hot" cx="163" cy="170" r="16" data-t="CARDIAC" data-v="HR __HR__ BPM &middot; BP __SBP__/__DBP__ &middot; __HEART__"/>
      <rect class="scan" x="40" y="0" width="220" height="3" fill="url(#sg)"/>
    </svg>
  </div>

  <div class="col">
    <div class="card" style="border-left-color:__C_HEART__"><small>CARDIAC MODEL</small>
      <b>__HR__ BPM</b><span>BP __SBP__/__DBP__</span><span>__HEART__</span></div>
    <div class="card" style="border-left-color:__C_STATUS__"><small>HEALTH SCORE</small>
      <b>__SCORE__ / 100</b><span>Twin status: __STATUS__</span></div>
    <div class="card" style="border-left-color:__C_SENSOR__"><small>SENSOR LINK</small>
      <b>__SENSOR__</b></div>
  </div>
</div>

<script>
  const tip = document.getElementById('tip');
  document.querySelectorAll('.hot').forEach(h => {
    h.addEventListener('mousemove', e => {
      tip.style.display = 'block';
      tip.style.left = (e.clientX + 12) + 'px';
      tip.style.top = (e.clientY + 12) + 'px';
      tip.innerHTML = h.dataset.t + '<br><b>' + h.dataset.v + '</b>';
    });
    h.addEventListener('mouseleave', () => { tip.style.display = 'none'; });
  });
  function toggleWave() {
    document.getElementById('arm').classList.toggle('waving');
    document.getElementById('fore').classList.toggle('waving');
  }
</script>
"""


def build_avatar(state, status, score, online=True, waving=False):
    organs = organ_status(state)
    beat = round(60 / max(30, min(200, state["heart_rate"])), 2)
    breath = round(60 / max(6, min(40, state["respiratory_rate"])), 2)
    values = {
        "__BEAT__": beat, "__BREATH__": breath,
        "__RIBS__": _ribs(), "__VERT__": _vertebrae(),
        "__WAVE__": "waving" if waving else "",
        "__C_BRAIN__": COLORS[organs["brain"]], "__C_LUNGS__": COLORS[organs["lungs"]],
        "__C_HEART__": COLORS[organs["heart"]], "__C_STATUS__": COLORS[status],
        "__C_SENSOR__": COLORS["normal"] if online else COLORS["critical"],
        "__BRAIN__": organs["brain"].upper(), "__LUNGS__": organs["lungs"].upper(),
        "__HEART__": organs["heart"].upper(), "__STATUS__": status.upper(),
        "__TEMP__": state["temperature"], "__SPO2__": state["spo2"], "__RR__": state["respiratory_rate"],
        "__HR__": state["heart_rate"], "__SBP__": state["systolic_bp"], "__DBP__": state["diastolic_bp"],
        "__SCORE__": score, "__SENSOR__": "ONLINE" if online else "OFFLINE",
    }
    html = TEMPLATE
    for key, val in values.items():
        html = html.replace(key, str(val))
    return html
