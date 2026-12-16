#!/usr/bin/env python3
"""Voronoi Conquest serisini yönet (durum depodaki "series" dalında, series.json).

  python3 series_tool.py show                 # şampiyon, seri, sıradaki dövüş, son 10 dövüş
  python3 series_tool.py queue BR ID          # bu ülkeleri sıradaki "yeni rakip" listesine ekle (yorum istekleri)
  python3 series_tool.py rematch GR           # sıradaki dövüşü GR'nin rövanşı yap
  python3 series_tool.py reset                # seriyi sıfırla (FIGHT #1'den başlar)
"""
import json, subprocess, sys, tempfile
from pathlib import Path

REMOTE = "https://github.com/omursnckdev/flagclash-videos"


def load():
    d = tempfile.mkdtemp()
    r = subprocess.run(["git", "clone", "-q", "--depth", "1", "-b", "series", REMOTE, d], capture_output=True)
    if r.returncode != 0:
        return {}
    p = Path(d) / "series.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save(st, msg):
    d = tempfile.mkdtemp()
    Path(d, "series.json").write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    Path(d, "README.md").write_text("Voronoi Conquest serisinin durumu (otomatik). Yönetmek için: python3 series_tool.py show | queue <ÜLKE_KODU> | reset\n", encoding="utf-8")
    g = lambda *a: subprocess.run(["git", *a], cwd=d, check=True, capture_output=True)
    g("init", "-q", "-b", "series"); g("add", "-A")
    g("-c", "user.name=flagclash-bot", "-c", "user.email=flagclash-bot@users.noreply.github.com", "commit", "-qm", msg)
    g("remote", "add", "origin", REMOTE); g("push", "-q", "-f", "origin", "series")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "show"
    st = load()
    st.setdefault("queue", []); st.setdefault("history", []); st.setdefault("buffs", {}); st.setdefault("abil", {})
    if cmd == "show":
        print(f"Son dövüş: FIGHT #{st.get('fight', 0)} · şampiyon: {st.get('champ')} ({st.get('streak', 0)} galibiyet)")
        print(f"Sıradaki: {'rövanş ' + st['rematch'] if st.get('rematch') else 'yeni rakip'} · sıra: {st['queue']}")
        print(f"Buff'lar: {st['buffs']} · yetenekler: {st['abil']}")
        for h in st["history"][-10:]:
            print(f"  #{h['n']} {h['a']} vs {h['b']} ({h['tag']}) → {h['winner']}  {h.get('date', '')}")
    elif cmd == "queue":
        add = [x.upper() for x in sys.argv[2:]]
        st["queue"] += [x for x in add if x not in st["queue"]]
        save(st, "series: queue " + " ".join(add)); print("sıra:", st["queue"])
    elif cmd == "rematch":
        st["rematch"] = sys.argv[2].upper(); save(st, "series: rematch " + st["rematch"]); print("sıradaki rövanş:", st["rematch"])
    elif cmd == "reset":
        save({}, "series: reset"); print("seri sıfırlandı")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
