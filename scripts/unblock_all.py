"""Supprime toutes les règles de blocage posées par l'IDS.
    sudo ./venv/bin/python scripts/unblock_all.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ids"))
import firewall  # noqa: E402

firewall.require_root()
ips = firewall.list_blocked()
firewall.unblock_all()
print(f"Débloquées : {ips or 'aucune'}")
