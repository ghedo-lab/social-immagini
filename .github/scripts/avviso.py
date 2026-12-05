"""Manda l'avviso ntfy 15 minuti prima di ogni post Instagram in programma.json.

Gira ogni 5 minuti su GitHub Actions. Per non mandare doppioni controlla
sul canale ntfy se l'avviso per quel post è già partito.
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ROMA = ZoneInfo("Europe/Rome")
TOPIC = os.environ["NTFY_TOPIC"]
BASE = "https://ntfy.sh"
ANTICIPO = timedelta(minutes=15)


def avvisi_gia_mandati():
    url = f"{BASE}/{TOPIC}/json?poll=1&since=24h"
    with urllib.request.urlopen(url, timeout=20) as r:
        righe = r.read().decode().splitlines()
    tag = set()
    for riga in righe:
        m = json.loads(riga)
        for t in m.get("tags", []):
            if t.startswith("avviso-"):
                tag.add(t)
    return tag


def manda(post):
    ora = datetime.fromisoformat(post["data_ora"]).astimezone(ROMA)
    chiave = "avviso-" + ora.strftime("%Y%m%d%H%M")
    titolo = post.get("titolo") or "post"
    azioni = [
        {"action": "http", "label": "Accendo il PC", "url": f"{BASE}/{TOPIC}",
         "method": "POST", "body": "ok", "clear": True},
        {"action": "http", "label": "Posticipa", "url": f"{BASE}/{TOPIC}",
         "method": "POST", "body": "posticipa", "clear": True},
    ]
    corpo = {
        "topic": TOPIC,
        "title": f"Post Instagram alle {ora:%H:%M}",
        "message": f"\"{titolo}\" esce alle {ora:%H:%M}. Accendi il PC oppure posticipa; "
                   "per pubblicare un post posticipato scrivi \"pronto\" qui.",
        "tags": [chiave, "calendar"],
        "priority": 4,
        "actions": azioni,
    }
    req = urllib.request.Request(BASE, data=json.dumps(corpo).encode(),
                                 headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=20)
    print("avviso mandato:", chiave)
    return chiave


def main():
    with open("programma.json", encoding="utf-8") as f:
        posts = json.load(f)["post"]
    adesso = datetime.now(ROMA)
    gia = None
    for p in posts:
        ora = datetime.fromisoformat(p["data_ora"]).astimezone(ROMA)
        # finestra: da 20 minuti prima fino all'ora del post (GitHub può ritardare il cron)
        if ora - ANTICIPO - timedelta(minutes=5) <= adesso < ora:
            if gia is None:
                gia = avvisi_gia_mandati()
            if "avviso-" + ora.strftime("%Y%m%d%H%M") not in gia:
                manda(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
