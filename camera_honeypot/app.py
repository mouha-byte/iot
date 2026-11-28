"""Honeypot « caméra IP » : imite l'interface d'administration d'une caméra
NetCam et journalise chaque visite, tentative de connexion et sonde d'URL
dans /logs/camera_honeypot.jsonl (un objet JSON par ligne).

Aucune connexion ne réussit jamais : c'est un leurre.
"""
import datetime
import json
import os

from flask import Flask, render_template_string, request

app = Flask(__name__)
LOG_FILE = "/logs/camera_honeypot.jsonl"

HTML_LOGIN = """<!doctype html><html><head><title>IPCam Admin v2.4</title></head>
<body style="font-family:Arial;margin:40px;background:#f4f4f4;">
  <div style="max-width:340px;margin:auto;background:#fff;padding:20px;border:1px solid #ccc;">
    <h2>NetCam HD-360 Login</h2>
    <form method="POST" action="/login">
      <label>User:</label><br><input name="username" value="admin"/><br><br>
      <label>Password:</label><br><input type="password" name="password"/><br><br>
      <button type="submit">Connexion</button>
    </form>
    {% if msg %}<p style="color:red;">{{ msg }}</p>{% endif %}
    <p style="font-size:10px;color:#999;">Firmware 2.4.17 &copy; NetCam</p>
  </div>
</body></html>"""


def log_event(event_type, extra=None):
    """Ajoute un événement au journal JSONL partagé avec le dashboard."""
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    entry = {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "service": "camera_web",
        "src_ip": request.remote_addr,
        "method": request.method,
        "path": request.path,
        "user_agent": request.headers.get("User-Agent", "")[:200],
        "event": event_type,
        "extra": extra or {},
    }
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")


@app.route("/", methods=["GET"])
def index():
    log_event("visit_login")
    return render_template_string(HTML_LOGIN, msg=None)


@app.route("/login", methods=["POST"])
def login():
    user = request.form.get("username", "")[:64]
    pwd = request.form.get("password", "")[:64]
    log_event("login_attempt", {"username": user, "password": pwd})
    return render_template_string(HTML_LOGIN, msg="Identifiants invalides.")  # 200, comme un vrai formulaire


@app.route("/<path:subpath>", methods=["GET", "POST"])
def catch_all(subpath):
    log_event("probe_endpoint", {"query": dict(request.args)})
    return "404 Not Found", 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
