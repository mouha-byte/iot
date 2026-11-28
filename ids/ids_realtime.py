"""IDS temps réel de la passerelle IoT.

Boucle : capture 2 s de trafic -> 7 caractéristiques par IP source ->
prédiction Random Forest -> si probabilité >= seuil : explication SHAP,
isolement iptables (INPUT + DOCKER-USER) et alerte JSON pour le dashboard.

Lancement (depuis la racine du projet) :
    sudo ./venv/bin/python ids/ids_realtime.py
"""
import datetime
import ipaddress
import json
import time

import joblib
import shap
from scapy.all import sniff

import firewall
from config import (ALERTS_FILE, GATEWAY_IP, IDS_THRESHOLD, IFACE, MODEL_PATH, STATUS_FILE,
                    WHITELIST_IPS)
from extract_features import FEATURE_COLS, packets_to_features
from shap_utils import attack_shap_values

WINDOW_SEC = 2.0


def top_shap_reasons(explainer, row_df, k=3):
    vals = attack_shap_values(explainer, row_df)[0]
    pairs = sorted(zip(FEATURE_COLS, vals, row_df.iloc[0]), key=lambda x: abs(x[1]), reverse=True)
    return [{"feature": f, "value": float(v), "impact": round(float(s), 3)} for f, s, v in pairs[:k]]


def capture_filter():
    """Seul le trafic du réseau local destiné à la passerelle est analysé : les
    réponses de serveurs Internet (mises à jour, DNS) ne sont jamais bloquées."""
    if not GATEWAY_IP:
        return "ip"
    lan = ipaddress.ip_network(f"{GATEWAY_IP}/24", strict=False)
    return f"ip and dst host {GATEWAY_IP} and src net {lan}"


def write_status(stats):
    STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATUS_FILE.write_text(json.dumps(stats))


def main():
    firewall.require_root()
    model = joblib.load(MODEL_PATH)
    explainer = shap.TreeExplainer(model)
    stats = {"started": datetime.datetime.now(datetime.timezone.utc).isoformat(),
             "iface": IFACE, "windows": 0, "packets": 0, "alerts": 0, "last_window": None}

    print(f"[IDS] Écoute sur {IFACE} | seuil={IDS_THRESHOLD} | liste blanche={sorted(WHITELIST_IPS)}")
    while True:
        t_window = time.perf_counter()
        pkts = sniff(iface=IFACE, timeout=WINDOW_SEC, filter=capture_filter(), store=True)
        df = packets_to_features(pkts, window_sec=WINDOW_SEC + 1)  # 1 seule fenêtre par capture
        stats["windows"] += 1
        stats["packets"] += len(pkts)
        stats["last_window"] = datetime.datetime.now(datetime.timezone.utc).isoformat()

        for idx, row in df.iterrows():
            src_ip = row["src_ip"]
            if src_ip in WHITELIST_IPS:
                continue
            X_row = df.loc[[idx], FEATURE_COLS]
            prob = float(model.predict_proba(X_row)[0][1])
            if prob < IDS_THRESHOLD:
                continue
            # Les paquets d'une IP déjà bloquée restent visibles par la capture
            # (elle a lieu avant iptables) : on ne répète pas l'alerte.
            if firewall.is_blocked(src_ip):
                continue

            reasons = top_shap_reasons(explainer, X_row)
            isolated = firewall.block(src_ip)
            # Temps entre le début de la fenêtre d'observation et la règle iptables posée
            response_ms = (time.perf_counter() - t_window) * 1000
            alert = {
                "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "src_ip": src_ip,
                "probability": round(prob, 3),
                "pkt_count": int(row["pkt_count"]),
                "syn_count": int(row["syn_count"]),
                "unique_dst_ports": int(row["unique_dst_ports"]),
                "isolated": isolated,
                "response_ms": round(response_ms, 1),
                "shap_top3": reasons,
            }
            ALERTS_FILE.parent.mkdir(parents=True, exist_ok=True)
            with open(ALERTS_FILE, "a") as f:
                f.write(json.dumps(alert) + "\n")
            stats["alerts"] += 1
            why = ", ".join(f"{r['feature']}={r['value']:g} ({r['impact']:+})" for r in reasons)
            print(f"[ALERTE] {src_ip} score={prob:.2f} isolé={isolated} "
                  f"en {response_ms:.0f} ms | SHAP: {why}")

        write_status(stats)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[IDS] Arrêt. Les règles iptables restent en place "
              "(sudo ./venv/bin/python scripts/unblock_all.py pour tout débloquer).")
