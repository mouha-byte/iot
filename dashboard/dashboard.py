"""Dashboard web de supervision de la passerelle IoT (Flask, port 5000).

Affiche : état de l'IDS, alertes IA + raisons SHAP, IPs isolées (avec bouton
« Débloquer »), télémétrie MQTT en direct, captures des honeypots Cowrie et caméra.
Protégé par HTTP Basic Auth (identifiants dans lab.env).

Lancement (root nécessaire pour iptables) :
    sudo ./venv/bin/python dashboard/dashboard.py
"""
import datetime
import hmac
import json
import os
import sys
import threading
from collections import deque
from pathlib import Path

from flask import Flask, Response, redirect, render_template_string, request

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ids"))
import firewall  # noqa: E402
from config import (ALERTS_FILE, CAMERA_LOG, COWRIE_LOG, DASHBOARD_PASSWORD,  # noqa: E402
                    DASHBOARD_USER, GATEWAY_IP, STATUS_FILE, WHITELIST_IPS)

app = Flask(__name__)
MQTT_MESSAGES = deque(maxlen=15)
MQTT_STATE = {"connected": False}


# ---------------------------------------------------------------- MQTT live
def start_mqtt_listener():
    """S'abonne à iot/# sur le broker local pour afficher la télémétrie ESP32."""
    try:
        import paho.mqtt.client as mqtt
    except ImportError:
        return

    def on_connect(client, userdata, flags, reason_code, properties=None):
        MQTT_STATE["connected"] = True
        client.subscribe("iot/#")

    def on_disconnect(client, userdata, *args):
        MQTT_STATE["connected"] = False

    def on_message(client, userdata, msg):
        MQTT_MESSAGES.appendleft({
            "time": datetime.datetime.now().strftime("%H:%M:%S"),
            "topic": msg.topic,
            "payload": msg.payload.decode("utf-8", "replace")[:120],
        })

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="gateway-dashboard")
    client.on_connect, client.on_disconnect, client.on_message = on_connect, on_disconnect, on_message
    client.connect_async("127.0.0.1", 1883, 30)
    client.loop_start()


# ---------------------------------------------------------------- helpers
def tail_jsonl(path, limit=15, predicate=None):
    path = Path(path)
    if not path.exists():
        return []
    items = deque(maxlen=limit)
    with open(path, errors="replace") as f:
        for line in f:
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if predicate is None or predicate(obj):
                items.append(obj)
    return list(reversed(items))


def ids_status():
    try:
        st = json.loads(Path(STATUS_FILE).read_text())
        last = datetime.datetime.fromisoformat(st["last_window"])
        st["alive"] = (datetime.datetime.now(datetime.timezone.utc) - last).total_seconds() < 10
        return st
    except Exception:
        return {"alive": False}


def count_lines(path):
    path = Path(path)
    if not path.exists():
        return 0
    with open(path, errors="replace") as f:
        return sum(1 for _ in f)


# ---------------------------------------------------------------- auth
@app.before_request
def require_auth():
    auth = request.authorization
    if not auth or not (hmac.compare_digest(auth.username or "", DASHBOARD_USER)
                        and hmac.compare_digest(auth.password or "", DASHBOARD_PASSWORD)):
        return Response("Authentification requise", 401,
                        {"WWW-Authenticate": 'Basic realm="Passerelle IoT"'})


HTML = """<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Passerelle IoT — Supervision</title>
<style>
 body{font-family:-apple-system,Arial,sans-serif;background:#0f172a;color:#e2e8f0;margin:20px;}
 h1{font-size:22px;margin:0 0 4px} h2{font-size:15px;margin:0 0 10px;color:#93c5fd}
 .sub{color:#94a3b8;font-size:13px;margin-bottom:16px}
 .kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:16px}
 .kpi{background:#1e293b;border:1px solid #334155;border-radius:8px;padding:12px}
 .kpi b{display:block;font-size:26px} .kpi span{color:#94a3b8;font-size:12px}
 .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(440px,1fr));gap:16px}
 .card{background:#1e293b;padding:14px;border-radius:8px;border:1px solid #334155;overflow-x:auto}
 table{width:100%;border-collapse:collapse;font-size:12.5px}
 th,td{border-bottom:1px solid #334155;padding:5px;text-align:left;vertical-align:top}
 th{color:#94a3b8;font-weight:600}
 .badge{background:#dc2626;color:#fff;padding:2px 6px;border-radius:4px;font-size:11px}
 .ok{color:#4ade80} .ko{color:#f87171} .muted{color:#94a3b8}
 button{background:#2563eb;color:#fff;border:0;padding:4px 9px;border-radius:4px;cursor:pointer;font-size:11px}
 button.red{background:#b91c1c} form{display:inline}
 code{color:#fbbf24}
</style></head><body>
<h1>Passerelle Sécurité IoT — Supervision temps réel</h1>
<div class="sub" id="status-line">rpi-gateway {{ gateway }} ·
 IDS : {% if status.alive %}<span class="ok">● actif</span> ({{ status.iface }}, {{ status.packets }} paquets analysés)
 {% else %}<span class="ko">● arrêté</span>{% endif %} ·
 MQTT : {% if mqtt_ok %}<span class="ok">● connecté</span>{% else %}<span class="ko">● déconnecté</span>{% endif %} ·
 liste blanche : <span class="muted">{{ whitelist|join(', ') }}</span></div>

<div class="kpis" id="kpis">
 <div class="kpi"><b>{{ n_alerts }}</b><span>alertes IDS</span></div>
 <div class="kpi"><b>{{ blocked|length }}</b><span>IPs isolées</span></div>
 <div class="kpi"><b>{{ n_cowrie }}</b><span>tentatives Telnet/SSH</span></div>
 <div class="kpi"><b>{{ n_cam }}</b><span>tentatives caméra</span></div>
</div>

<div class="grid" id="grid">
 <div class="card"><h2>Alertes IDS IA &amp; explicabilité SHAP</h2>
  <table><tr><th>Heure</th><th>IP</th><th>Score</th><th>Raisons SHAP (valeur, impact)</th><th>Réponse</th></tr>
  {% for a in alerts %}<tr>
   <td>{{ a.timestamp[11:19] }}</td><td><b>{{ a.src_ip }}</b></td>
   <td><span class="badge">{{ a.probability }}</span></td>
   <td>{% for r in a.shap_top3 %}<code>{{ r.feature }}</code>={{ r.value }} ({{ r.impact }})<br>{% endfor %}</td>
   <td>{% if a.isolated %}isolée en {{ a.response_ms }} ms{% else %}détectée{% endif %}</td>
  </tr>{% else %}<tr><td colspan="5" class="muted">Aucune alerte.</td></tr>{% endfor %}
  </table></div>

 <div class="card"><h2>IPs isolées (iptables INPUT + DOCKER-USER)</h2>
  <table><tr><th>IP</th><th>Action</th></tr>
  {% for ip in blocked %}<tr><td><b>{{ ip }}</b></td><td>
   <form method="post" action="/unblock"><input type="hidden" name="ip" value="{{ ip }}"><button>Débloquer</button></form>
  </td></tr>{% else %}<tr><td colspan="2" class="muted">Aucune IP isolée.</td></tr>{% endfor %}
  </table>
  {% if blocked %}<br><form method="post" action="/unblock_all"><button class="red">Tout débloquer</button></form>{% endif %}
 </div>

 <div class="card"><h2>Télémétrie MQTT en direct (iot/#)</h2>
  <table><tr><th>Heure</th><th>Topic</th><th>Message</th></tr>
  {% for m in mqtt %}<tr><td>{{ m.time }}</td><td><code>{{ m.topic }}</code></td><td>{{ m.payload }}</td></tr>
  {% else %}<tr><td colspan="3" class="muted">En attente de messages…</td></tr>{% endfor %}
  </table></div>

 <div class="card"><h2>Honeypot Cowrie (Telnet / SSH)</h2>
  <table><tr><th>Heure</th><th>IP</th><th>Événement</th><th>Détails</th></tr>
  {% for c in cowrie %}<tr><td>{{ c.timestamp[11:19] }}</td><td>{{ c.src_ip }}</td>
   <td>{{ c.eventid|replace('cowrie.', '') }}</td>
   <td>{% if c.username is defined %}{{ c.username }} / {{ c.password }}{% endif %}{% if c.input is defined %}<code>{{ c.input }}</code>{% endif %}</td>
  </tr>{% else %}<tr><td colspan="4" class="muted">Aucune capture.</td></tr>{% endfor %}
  </table></div>

 <div class="card"><h2>Honeypot caméra IP (port 8080)</h2>
  <table><tr><th>Heure</th><th>IP</th><th>Événement</th><th>Détails</th></tr>
  {% for c in cam %}<tr><td>{{ c.timestamp[11:19] }}</td><td>{{ c.src_ip }}</td><td>{{ c.event }}</td>
   <td>{{ c.path }} {% if c.extra.username is defined %}{{ c.extra.username }} / {{ c.extra.password }}{% endif %}</td>
  </tr>{% else %}<tr><td colspan="4" class="muted">Aucune capture.</td></tr>{% endfor %}
  </table></div>
</div>
<script>
// Actualise le contenu toutes les 4 s sans recharger la page (pas de chargement permanent)
setInterval(async () => {
  try {
    const r = await fetch(location.pathname, {cache: "no-store", signal: AbortSignal.timeout(3500)});
    if (!r.ok) return;
    const doc = new DOMParser().parseFromString(await r.text(), "text/html");
    ["status-line", "kpis", "grid"].forEach(id =>
      document.getElementById(id).replaceWith(doc.getElementById(id)));
  } catch (e) { /* passerelle momentanément injoignable : on réessaie */ }
}, 4000);
</script></body></html>"""

COWRIE_EVENTS = {"cowrie.login.failed", "cowrie.login.success", "cowrie.command.input",
                 "cowrie.session.connect"}


@app.route("/")
def home():
    # render_template_string échappe automatiquement le HTML : les données saisies
    # par les attaquants (identifiants, chemins) ne peuvent pas injecter de script.
    return render_template_string(
        HTML,
        gateway=GATEWAY_IP,
        whitelist=sorted(WHITELIST_IPS),
        status=ids_status(),
        mqtt_ok=MQTT_STATE["connected"],
        alerts=tail_jsonl(ALERTS_FILE),
        blocked=firewall.list_blocked(),
        mqtt=list(MQTT_MESSAGES),
        cowrie=tail_jsonl(COWRIE_LOG, predicate=lambda e: e.get("eventid") in COWRIE_EVENTS),
        cam=tail_jsonl(CAMERA_LOG),
        n_alerts=count_lines(ALERTS_FILE),
        n_cowrie=len(tail_jsonl(COWRIE_LOG, 100000,
                                lambda e: e.get("eventid", "").startswith("cowrie.login"))),
        n_cam=len(tail_jsonl(CAMERA_LOG, 100000, lambda e: e.get("event") == "login_attempt")),
    )


@app.route("/unblock", methods=["POST"])
def unblock():
    firewall.unblock(request.form.get("ip", ""))
    return redirect("/")


@app.route("/unblock_all", methods=["POST"])
def unblock_all():
    firewall.unblock_all()
    return redirect("/")


if __name__ == "__main__":
    firewall.require_root()
    if DASHBOARD_PASSWORD == "change-moi":
        print("[dashboard] ATTENTION : changez DASHBOARD_PASSWORD dans lab.env")
    start_mqtt_listener()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
