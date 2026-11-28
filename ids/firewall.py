"""Isolement des IPs malveillantes avec iptables.

IMPORTANT : le trafic vers les ports publiés par Docker (23, 1883, 8080, 2222)
ne passe PAS par la chaîne INPUT mais par FORWARD. On bloque donc dans INPUT
(services de la VM) ET dans DOCKER-USER (conteneurs honeypots / broker).

Doit être exécuté en root (sudo).
"""
import datetime
import ipaddress
import json
import os
import subprocess

from config import FIREWALL_LOG, WHITELIST_IPS

CHAINS = ("INPUT", "DOCKER-USER")


def _iptables(*args):
    try:
        return subprocess.run(["iptables", *args], capture_output=True, text=True)
    except FileNotFoundError:  # iptables absent (ex. test hors de la VM)
        return subprocess.CompletedProcess(args, 127, "", "iptables introuvable")


def _valid_ip(ip):
    try:
        ipaddress.IPv4Address(ip)
        return True
    except ValueError:
        return False


def _log(action, ip, ok):
    FIREWALL_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(FIREWALL_LOG, "a") as f:
        f.write(json.dumps({
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "action": action, "ip": ip, "ok": ok}) + "\n")


def require_root():
    if os.geteuid() != 0:
        raise SystemExit("Ce programme doit être lancé avec sudo (iptables).")


def is_blocked(ip):
    return _valid_ip(ip) and _iptables("-C", "INPUT", "-s", ip, "-j", "DROP").returncode == 0


def block(ip):
    """Bloque l'IP dans INPUT et DOCKER-USER. Renvoie True si un blocage a été ajouté."""
    if not _valid_ip(ip) or ip in WHITELIST_IPS:
        return False
    added = False
    for chain in CHAINS:
        if _iptables("-C", chain, "-s", ip, "-j", "DROP").returncode != 0:
            res = _iptables("-I", chain, "1", "-s", ip, "-j", "DROP")
            added = added or res.returncode == 0
            if res.returncode != 0:
                print(f"[firewall] {chain}: {res.stderr.strip()}")
    _log("block", ip, added)
    return added


def unblock(ip):
    if not _valid_ip(ip):
        return False
    for chain in CHAINS:
        while _iptables("-D", chain, "-s", ip, "-j", "DROP").returncode == 0:
            pass
    _log("unblock", ip, True)
    return True


def list_blocked():
    """IPs actuellement bloquées dans INPUT."""
    out = _iptables("-S", "INPUT").stdout.splitlines()
    ips = []
    for line in out:
        parts = line.split()
        if "-s" in parts and parts[-1] == "DROP":
            ips.append(parts[parts.index("-s") + 1].split("/")[0])
    return ips


def unblock_all():
    for ip in list_blocked():
        unblock(ip)
