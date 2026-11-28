"""Extraction de caractéristiques de flux réseau.

Les paquets sont regroupés par fenêtre de 2 s et par IP source ; pour chaque
groupe on calcule 7 variables simples, identiques en apprentissage (pcap)
et en temps réel (sniff), ce qui garantit la cohérence du modèle.

Usage :
    python ids/extract_features.py <capture.pcap> <label 0|1> <sortie.csv> [--src IP]
"""
import argparse

import pandas as pd

FEATURE_COLS = [
    "pkt_count",          # nombre de paquets émis par l'IP dans la fenêtre
    "byte_count",         # volume total en octets
    "avg_pkt_len",        # taille moyenne d'un paquet
    "syn_count",          # nombre de SYN TCP (scan / brute-force)
    "unique_dst_ports",   # nombre de ports destination distincts (scan)
    "has_mqtt_port",      # trafic vers 1883 ?
    "has_honeypot_port",  # trafic vers un port piégé (23, 2222, 8080) ?
]

HONEYPOT_PORTS = {23, 2222, 8080}
MQTT_PORT = 1883


def packets_to_features(packets, window_sec=2.0, label=None, only_src=None):
    """Transforme une liste de paquets Scapy en DataFrame de fenêtres."""
    from scapy.all import IP, TCP, UDP  # import local : chargement de Scapy lent

    packets = [p for p in packets if IP in p]
    if only_src:
        packets = [p for p in packets if p[IP].src == only_src]
    if not packets:
        return pd.DataFrame()

    t0 = float(packets[0].time)
    buckets = {}
    for pkt in packets:
        w_id = int((float(pkt.time) - t0) // window_sec)
        buckets.setdefault((w_id, pkt[IP].src), []).append(pkt)

    rows = []
    for (w_id, src), pkts in buckets.items():
        byte_count = sum(len(p) for p in pkts)
        syn_count = 0
        dst_ports = set()
        for p in pkts:
            if TCP in p:
                dst_ports.add(int(p[TCP].dport))
                flags = int(p[TCP].flags)
                if flags & 0x02 and not flags & 0x10:  # SYN sans ACK = ouverture de connexion
                    syn_count += 1
            elif UDP in p:
                dst_ports.add(int(p[UDP].dport))

        row = {
            "window": w_id,
            "src_ip": src,
            "pkt_count": len(pkts),
            "byte_count": byte_count,
            "avg_pkt_len": round(byte_count / len(pkts), 2),
            "syn_count": syn_count,
            "unique_dst_ports": len(dst_ports),
            "has_mqtt_port": int(MQTT_PORT in dst_ports),
            "has_honeypot_port": int(bool(dst_ports & HONEYPOT_PORTS)),
        }
        if label is not None:
            row["label"] = label
        rows.append(row)
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description="pcap -> CSV de caractéristiques")
    parser.add_argument("pcap")
    parser.add_argument("label", type=int, choices=[0, 1], help="0 = normal, 1 = attaque")
    parser.add_argument("out_csv")
    parser.add_argument("--src", help="ne garder que les paquets émis par cette IP")
    args = parser.parse_args()

    from scapy.all import rdpcap

    pkts = rdpcap(args.pcap)
    df = packets_to_features(pkts, label=args.label, only_src=args.src)
    df.to_csv(args.out_csv, index=False)
    print(f"{len(pkts)} paquets -> {len(df)} fenêtres sauvegardées dans {args.out_csv}")


if __name__ == "__main__":
    main()
