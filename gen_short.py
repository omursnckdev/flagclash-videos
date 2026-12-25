#!/usr/bin/env python3
"""FlagClashSim otomatik Short üretici.

Country Battle Studio'yu (studio.html) başsız Chrome'da açar, rastgele bir içerik
seçer, videoyu dışa aktarır, sesi YouTube için AAC'ye çevirir ve meta.json yazar.

Kullanım:
  python3 gen_short.py --studio studio.html --out out/ [--seed 123] [--force-home auto|yes|no]
Çıktı: out/<ad>.mp4, out/<ad>_thumbnail.png, out/<ad>_info.txt, out/meta.json
"""
import argparse, asyncio, json, os, random, shutil, subprocess, sys, time
from pathlib import Path

HOME_SHARE = 1 / 5  # Türkiye / Osmanlı'nın kazanmaya zorlandığı videoların oranı
# İzleyicisi çok olan ülkeler ara sıra kazansın (kanal izlenmeleri, Aralık 2026: Endonezya en büyük yabancı kitle)
FAV_SHARE = 0.15
FAV_WEIGHTS = {"ID": 30, "BR": 12, "VN": 12, "MX": 10, "DE": 10, "AZ": 10, "IN": 8, "MY": 8}
# Ülke kazandırılabilen modlar (imparatorluk: ülke yok, data: her ülkenin verisi yok, teams: takım kazanır)
# territory çıkarıldı (14 Aralık 2026, Ömür: izlenmesi çok düşük)
FAV_MODES = ["race", "weapons", "escape", "plinko", "buckets", "swarm", "classic", "onevsn", "horde", "merge"]


def pick(rnd, weights):
    keys = list(weights)
    return rnd.choices(keys, weights=[weights[k] for k in keys])[0]


SUPERPOWER_CHANCE = 0.66  # yarış dışındaki modlarda süper güç açık olma olasılığı
# Arcade modları: silahlı top düellosu, çemberden kaçış, plinko eleme → kaç ülke (ağırlık)
ARCADE_COUNTS = {"weapons": {2: 60, 3: 15, 4: 25}, "escape": {5: 20, 6: 45, 8: 35}, "plinko": {6: 40, 7: 40, 8: 20},
                 "buckets": {5: 30, 6: 45, 7: 25}, "swarm": {3: 25, 4: 35, 5: 25, 6: 15}, "horde": {2: 100},
                 "rps": {3: 100}, "merge": {8: 100}, "conquest": {2: 100}}  # conquest yalnız seri saatinde (ALL_MODES'ta yok)
# 1 vs 100.000 (trend, 16 Aralık 2026): ordunun büyüklüğü (ağırlık)
HORDE_SIZES = {10000: 15, 50000: 25, 100000: 60}
# rps (taş-kâğıt-makas) ve merge (final form) — 17 Aralık 2026. rps'te ülke yok → Türkiye/izleyici kazandırma videolarında yok.
ALL_MODES = ["race", "weapons", "escape", "plinko", "buckets", "swarm", "onevsn", "classic", "teams", "empires", "data", "horde", "rps", "merge"]  # territory çıkarıldı
FORCED_MODES = [m for m in ALL_MODES if m not in ("teams", "rps")]
RPS_THEMES = {"rps": 70, "elements": 30}

# ---- Voronoi Conquest serisi (FIGHT #N) — 17 Aralık 2026 ----
# Her akşam (20:00-22:59 İstanbul çalışması = 21:00 videosu) numaralı bir dövüş. Diğer saatlerde normal rastgele mod.
# Kural: kazanan şampiyon kalır (👑). Normal bir dövüşü kaybeden, bir sonraki dövüşe +1 BUFF ile rövanşa gelir.
# Rövanştan sonra her zaman yeni bir rakip gelir (önce series.json "queue" sırası, yoksa izleyici ülkeleri / rastgele).
# Durum, depodaki "series" dalında series.json olarak tutulur (run_short.sh okur/yazar).
SERIES_HOURS = ()  # 23 Aralık 2026: Voronoi Conquest serisi kapatıldı (istatistikler kötü). Geri açmak için (20, 21, 22).
CQ_ABILS = ["ricochet", "splitter", "spread", "bomber", "comet", "wave"]
# Serinin 6 ana ülkesi ve imza yetenekleri (Studio'daki CQ_ROSTER ile aynı). Rakiplerin çoğu bu kadrodan gelir.
SERIES_ROSTER = {"TR": "ricochet", "ID": "splitter", "BR": "spread", "VN": "bomber", "MX": "comet", "DE": "wave"}
ROSTER_SHARE = 0.75
SERIES_BUFF_MAX = 4


def series_default():
    return {"fight": 0, "champ": None, "streak": 0, "rematch": None, "abil": {}, "buffs": {}, "queue": [], "history": []}


def series_plan(state, rnd, pool_ids):
    st = {**series_default(), **(state or {})}
    n = st["fight"] + 1
    champ = st["champ"] if st["champ"] in pool_ids else None
    recent = [h.get(k) for h in st["history"][-3:] for k in ("a", "b")]
    if not champ:
        a, b, tag = "TR", rnd.choice([k for k in SERIES_ROSTER if k != "TR" and k in pool_ids]), "first"
    elif st.get("rematch") in pool_ids and st["rematch"] != champ:
        a, b, tag = st["rematch"], champ, "rematch"
    else:
        a = None
        while st["queue"]:
            q = st["queue"].pop(0)
            if q in pool_ids and q != champ:
                a = q
                break
        if not a:
            roster = [k for k in SERIES_ROSTER if k in pool_ids and k != champ and k not in recent[-2:]]
            fav = [k for k in FAV_WEIGHTS if k in pool_ids and k != champ and k not in recent]
            rest = [k for k in pool_ids if k != champ and k not in recent]
            r = rnd.random()
            a = rnd.choice(roster) if roster and r < ROSTER_SHARE else pick(rnd, {k: FAV_WEIGHTS[k] for k in fav}) if fav and r < ROSTER_SHARE + 0.1 else rnd.choice(rest)
        b, tag = champ, "new"
    for me, opp in ((a, b), (b, a)):  # her ülkenin kalıcı yeteneği (ilk geldiğinde rakibinkinden farklı seçilir)
        if me in SERIES_ROSTER:
            st["abil"][me] = SERIES_ROSTER[me]
        elif st["abil"].get(me) not in CQ_ABILS:
            st["abil"][me] = rnd.choice([x for x in CQ_ABILS if x != st["abil"].get(opp)])
    plan = {"n": n, "tag": tag, "a": a, "b": b, "champ": champ, "streak": st["streak"] if champ else 0,
            "abil": {a: st["abil"][a], b: st["abil"][b]},
            "buffs": {a: st["buffs"].get(a, 0), b: st["buffs"].get(b, 0)},
            "force": rnd.choice([a, b])}  # yazı-tura: üretici bu tarafın comeback'le kazandığı maçı arar (bulamazsa doğal sonuç)
    return st, plan


def series_after(st, plan, winner):
    """Dövüş sonucu: şampiyon / seri / rövanş / buff güncelle."""
    a, b = plan["a"], plan["b"]
    loser = b if winner == a else a
    if winner == st.get("champ"):
        st["streak"] = st.get("streak", 0) + 1
    else:
        st["champ"], st["streak"] = winner, 1
    if plan["tag"] in ("first", "new"):
        st["rematch"] = loser
        st["buffs"][loser] = min(SERIES_BUFF_MAX, st["buffs"].get(loser, 0) + 1)
    else:
        st["rematch"] = None
    st["fight"] = plan["n"]
    st["history"] = (st["history"] + [{"n": plan["n"], "a": a, "b": b, "tag": plan["tag"], "winner": winner,
                                       "date": time.strftime("%Y-%m-%d %H:%M")}])[-300:]
    return st


def series_slot():
    try:
        from zoneinfo import ZoneInfo
        import datetime
        return datetime.datetime.now(ZoneInfo("Europe/Istanbul")).hour in SERIES_HOURS
    except Exception:
        return False
RPS_SIZES = {25: 20, 35: 60, 50: 20}


def build_config(rnd, forced, pool_ids, presets, force_mode=None, fav=None):
    """Rastgele mod/harita/kazanan ayarları (Studio'nun settings nesnesine yazılır)."""
    # Test dönemi (13–27 Aralık 2026): tüm modlar eşit pay. Sonra izlenmelere göre yeniden ağırlıklandır.
    # (teams modunda Türkiye kazandırılamaz, o yüzden "Türkiye kazanır" videolarında yok)
    mode = rnd.choice(FAV_MODES if fav else FORCED_MODES if forced else ALL_MODES)
    if force_mode:  # test için: --mode ile belirli bir mod
        mode = force_mode
    if mode == "rps":  # ülke yok: izleyici ülkesi kazandırılamaz
        fav = None
    battle_map = pick(rnd, {"normal": 40, "shrink": 15, "blackhole": 15, "spinners": 15, "portals": 15})
    cfg = {"mode": mode, "map": "normal", "superpowers": False, "picks": [], "empirePicks": [],
           "includeHome": True, "homeWins": False, "hook": True, "music": True}  # music: kodla üretilen telifsiz phonk beat  # hook: kazananın en zor anıyla aç + geri sar (destekleyen modlarda)
    home_on = forced or rnd.random() < 0.6
    cfg["favWins"] = None
    if mode == "race":
        cfg.update(raceMap=pick(rnd, {"mixed": 15, "plinko": 15, "pinball": 20, "hardcore": 30, "lava": 20}),
                   raceCount=pick(rnd, {8: 35, 10: 40, 12: 25}),
                   includeHome=home_on, homeWins=forced)
    elif mode == "onevsn":
        hero = "TR" if (forced or rnd.random() < 0.4) else rnd.choice([i for i in pool_ids if i != "TR"])
        cfg["ovn"] = {"hero": hero,
                      "group": pick(rnd, {"world": 25, "nato": 15, "brics": 15, "g7": 15, "europe": 10, "asia": 10, "americas": 5, "allies": 5}),
                      "count": pick(rnd, {3: 30, 4: 35, 5: 35}),
                      "force": "hero" if forced else pick(rnd, {"random": 60, "rest": 25, "hero": 15})}
    elif mode == "classic":
        cfg.update(map=battle_map, includeHome=home_on, homeWins=forced)
    elif mode == "teams":
        cfg.update(preset=rnd.choice([p for p in presets if p != "custom"]),
                   perTeam=pick(rnd, {3: 35, 4: 40, 5: 25}),
                   force=pick(rnd, {"random": 60, "A": 20, "B": 20}),
                   map=battle_map,
                   customA=[], customB=[])
    elif mode == "empires":
        cfg.update(includeHome=home_on, homeWins=forced, map=battle_map)
    elif mode == "data":
        cfg.update(stat=rnd.choice(["military", "population", "gdp", "olympics"]), includeHome=home_on, homeWins=forced)
    elif mode == "territory":
        cfg.update(includeHome=home_on, homeWins=forced)
    elif mode in ARCADE_COUNTS:
        cfg.update(includeHome=home_on, homeWins=forced)
        cfg[mode + "Count"] = pick(rnd, ARCADE_COUNTS[mode])
        if mode == "horde":
            cfg["hordeSize"] = pick(rnd, HORDE_SIZES)
        if mode == "rps":
            cfg.update(rpsTheme=pick(rnd, RPS_THEMES), rpsSize=pick(rnd, RPS_SIZES), includeHome=False, homeWins=False)
    if fav:  # izleyici ülkesi kazanır: seçimlere eklenir, Türkiye kazanmaya zorlanmaz
        cfg["favWins"] = fav  # (onevsn'de Studio bunu yok sayar; kahraman zaten kazanır)
        if mode == "onevsn":
            cfg["ovn"].update(hero=fav, force="hero")
        else:
            cfg.update(picks=[fav], homeWins=False)
    if mode != "race" and mode not in ARCADE_COUNTS:  # yarış ve arcade modlarında süper güç yok
        cfg["superpowers"] = rnd.random() < SUPERPOWER_CHANCE
    return cfg


def describe(cfg, forced):
    m = cfg["mode"]
    parts = [m]
    if m == "race" and cfg.get("raceVs"): parts.append(f"{cfg['raceMap']} · {cfg['raceVs']['n']} {cfg['raceVs']['id']} vs {cfg['raceVs']['n']} countries")
    elif m == "race": parts.append(f"{cfg['raceMap']} · {cfg['raceCount']} racers")
    if m == "onevsn": parts.append(f"{cfg['ovn']['hero']} vs {cfg['ovn']['count']} {cfg['ovn']['group']}")
    if m == "teams": parts.append(cfg["preset"])
    if m == "data": parts.append(cfg["stat"])
    if m == "conquest" and cfg.get("series"):
        S = cfg["series"]
        parts.append(f"FIGHT #{S['n']} · {S['a']} vs {S['b']} · {S['tag']}" + (f" · champion {S['champ']}" if S.get("champ") else ""))
    if m == "horde": parts.append(f"1 vs {cfg['hordeSize']:,}")
    elif m == "rps": parts.append(f"{cfg['rpsTheme']} · {cfg['rpsSize']} each")
    elif m == "merge": parts.append("final form")
    elif m in ARCADE_COUNTS:
        n = cfg[m + "Count"]
        parts.append("1v1 duel" if m == "weapons" and n == 2 else f"{n} countries")
    if cfg.get("superpowers"): parts.append("superpowers")
    if cfg.get("map", "normal") != "normal" and m != "race": parts.append(cfg["map"])
    if forced: parts.append("Ottoman wins" if m == "empires" else "Türkiye wins")
    if cfg.get("favWins"): parts.append(f"{cfg['favWins']} wins (audience country)")
    return " · ".join(parts)


def chrome_path():
    for p in ["/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser"]:
        if os.path.exists(p):
            return p
    return None


async def export(studio, out, cfg_builder, timeout_s):
    from playwright.async_api import async_playwright
    out.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        exe = chrome_path()
        browser = await p.chromium.launch(executable_path=exe) if exe else await p.chromium.launch()
        ctx = await browser.new_context(viewport={"width": 560, "height": 1000}, accept_downloads=True)
        page = await ctx.new_page()
        errors, saved = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))

        async def on_dl(d):
            path = out / d.suggested_filename
            await d.save_as(str(path))
            saved.append(path)
        page.on("download", lambda d: asyncio.ensure_future(on_dl(d)))

        await page.goto(Path(studio).resolve().as_uri())
        await page.evaluate("() => { try { localStorage.clear(); } catch (e) {} }")
        pool_ids = await page.evaluate("() => POOL.map(c => c.id)")
        presets = await page.evaluate("() => Object.keys(PRESETS)")
        cfg = cfg_builder(pool_ids, presets)
        await page.evaluate("""(cfg) => {
            Object.assign(settings, cfg);
            if (cfg.ovn) settings.ovn = Object.assign({}, settings.ovn, cfg.ovn);
            saveSettings();
            refreshSettingsUI();
        }""", cfg)
        await page.click("#recordBtn")
        await page.wait_for_function("() => lastExport !== null || /failed|isn't supported/.test(document.getElementById('exportInfo').textContent)",
                                     timeout=timeout_s * 1000)
        await page.wait_for_timeout(2500)  # kapak ve txt indirmeleri
        info = await page.evaluate("""() => ({
            ok: !!lastExport,
            msg: document.getElementById('exportInfo').textContent,
            title: lastFiles ? lastFiles.title : null,
            desc: lastFiles ? lastFiles.desc : null,
            base: lastFiles ? lastFiles.base : null,
            seconds: lastExport ? lastExport.seconds : null,
            hook: lastExport ? lastExport.hook : null,
            winner: winner ? winner.name : null,
            lineup: countries.map(c => c.name)
        })""")
        # Etiketler için: başlıktaki bayraklardan ülke adları (export sonrası kadro sıfırlanır)
        flag_names = await page.evaluate("() => [...POOL, ...EMPIRES].map(c => [flagEmoji(c.id), c.name]).filter(x => x[0])")
        t = info.get("title") or ""
        info["lineup"] = [n for f, n in flag_names if f and f in t]
        await browser.close()
        return cfg, info, saved, errors


def winner_from_base(base):
    """Dosya adı: <mod>[-harita]_<kazanan>-wins_<YYYY-MM-DD>_<saat>  →  kazanan kimliği"""
    import re
    m = re.match(r"^[^_]+_(.+?)-wins_\d{4}-\d\d-\d\d", base or "")
    return m.group(1) if m else None


def to_aac(src, dst):
    """Linux Chrome AAC kodlayamaz (Opus yazar): sesi AAC'ye çevir, videoya dokunma."""
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_name",
                            "-of", "csv=p=0", str(src)], capture_output=True, text=True).stdout.strip()
    if probe in ("", "aac"):
        shutil.copyfile(src, dst)
        return probe or "none"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", str(dst)], check=True)
    return "aac (from " + probe + ")"


def make_tags(title, info, cfg):
    tags = ["countryballs", "country balls", "simulation", "shorts", "who wins", "flags", "countries"]
    tags += [w.lstrip("#") for w in title.split() if w.startswith("#")]
    m = cfg["mode"]
    tags += {"race": ["marble race", "marble run", "country race"], "onevsn": ["1 vs 5", "underdog"],
             "teams": ["team battle"], "empires": ["empires", "history"], "data": ["data", "comparison"],
             "territory": ["territory war"], "classic": ["country battle"],
             "weapons": ["weapon balls", "ball battle", "sword vs spear"],
             "escape": ["escape the circle", "bouncing balls", "satisfying"],
             "plinko": ["plinko", "galton board", "satisfying"],
             "buckets": ["plinko", "galton board", "satisfying", "bucket race"],
             "swarm": ["clone wars", "every bounce", "satisfying", "ball battle"],
             "horde": [f"1 vs {cfg.get('hordeSize', 100000)}", "1 ball vs army", "ball battle", "satisfying"],
             "rps": (["rock paper scissors", "rock paper scissors simulation"] if cfg.get("rpsTheme") != "elements" else ["water vs fire vs grass", "elements battle"]) + ["who wins", "satisfying", "comeback"],
             "merge": ["merge", "final form", "suika", "satisfying", "merge balls"],
             "conquest": ["voronoi", "voronoi conquest", "territory war", "laser battle", "who wins", "fight", "rematch"]}.get(m, [])
    if cfg.get("raceVs"):
        n = cfg["raceVs"]["n"]
        tags += [f"{n} vs {n}", f"{n} vs {n} marble race", "marble race vs countries"]
    if m == "rps":  # ülke etiketleri yok
        tags = [t for t in tags if t not in ("countryballs", "country balls", "flags", "countries")]
    if cfg.get("superpowers"): tags.append("superpowers")
    for n in info.get("lineup") or []:
        tags.append(n.lower().replace("\u0307", ""))
    seen, outl, total = set(), [], 0
    for t in tags:
        t = t.strip()
        if not t or t in seen: continue
        if total + len(t) + 1 > 450: break  # YouTube etiket toplamı ~500 karakter
        seen.add(t); outl.append(t); total += len(t) + 1
    return outl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--studio", default=str(Path(__file__).with_name("studio.html")))
    ap.add_argument("--out", default="out")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--force-home", choices=["auto", "yes", "no"], default="auto")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--mode", default=None, help="test için belirli mod (ör. weapons, escape, plinko)")
    ap.add_argument("--fav", default=None, help="test için: bu ülke kazanır (ör. ID)")
    ap.add_argument("--series", choices=["auto", "yes", "no"], default="auto", help="Voronoi Conquest serisi (auto: 20-22 saatleri)")
    ap.add_argument("--series-state", default=None, help="series.json (girdi)")
    ap.add_argument("--series-out", default=None, help="güncellenmiş series.json (çıktı)")
    ap.add_argument("--race-vs", default=None, help="bilye yarışı: 25 aynı ülke vs 25 farklı ülke (ör. IN ya da IN:25); ilk bitiren kazanır, kazanan rastgele")
    a = ap.parse_args()
    if a.race_vs:  # 25 Aralık 2026: "25 India vs 25 countries" marble race (Ömür)
        a.mode, a.force_home, a.fav = "race", "no", None
    seed = a.seed if a.seed is not None else int(time.time())
    rnd = random.Random(seed)
    roll = rnd.random()
    forced = {"yes": True, "no": False}.get(a.force_home, roll < HOME_SHARE)
    fav = a.fav
    if fav is None and a.force_home == "auto" and HOME_SHARE <= roll < HOME_SHARE + FAV_SHARE:
        fav = pick(rnd, FAV_WEIGHTS)
    if fav: forced = False
    is_series = a.mode is None and (a.series == "yes" or (a.series == "auto" and series_slot())) or a.mode == "conquest" and a.series == "yes"
    series_state = None
    if is_series:
        forced, fav = False, None
        try:
            series_state = json.loads(Path(a.series_state).read_text(encoding="utf-8")) if a.series_state and Path(a.series_state).exists() else None
        except Exception:
            series_state = None
    holder = {}

    def builder(pool, presets):
        if a.race_vs:
            vid, _, vn = a.race_vs.upper().partition(":")
            cfg = build_config(rnd, False, pool, presets, "race", None)
            cfg.update(raceVs={"id": vid, "n": int(vn or 25)}, includeHome=False, homeWins=False, favWins=None, picks=[])
            return cfg
        if not is_series:
            return build_config(rnd, forced, pool, presets, a.mode, fav)
        st, plan = series_plan(series_state, rnd, pool)
        holder["st"], holder["plan"] = st, plan
        return {"mode": "conquest", "map": "normal", "superpowers": False, "picks": [], "empirePicks": [],
                "includeHome": False, "homeWins": False, "favWins": None, "hook": True, "music": True, "conquestCount": 2, "series": plan}
    out = Path(a.out)
    t0 = time.time()
    cfg, info, saved, errors = asyncio.run(export(a.studio, out, builder, a.timeout))
    result = {"ok": False, "seed": seed, "forced_home": forced, "config": cfg, "summary": describe(cfg, forced),
              "page_errors": errors, "message": info.get("msg")}
    mp4s = [p for p in saved if p.suffix == ".mp4"]
    if not info.get("ok") or not mp4s:
        print(json.dumps(result, ensure_ascii=False, indent=1)); sys.exit(1)
    src = mp4s[0]
    final = out / (src.stem + "_yt.mp4")
    audio = to_aac(src, final)
    title = info["title"]
    meta = {**result, "ok": True, "file": str(final), "thumbnail": next((str(p) for p in saved if p.suffix == ".png"), None),
            "title": title, "description": info["desc"], "tags": make_tags(title, info, cfg),
            "winner": winner_from_base(info.get("base")),
            "lineup": info.get("lineup"), "seconds": info.get("seconds"), "hook": info.get("hook"),
            "size_mb": round(final.stat().st_size / 1e6, 1), "audio": audio, "render_s": round(time.time() - t0)}
    if is_series and holder.get("plan") and meta["winner"] in (holder["plan"]["a"], holder["plan"]["b"]):
        st = series_after(holder["st"], holder["plan"], meta["winner"])
        meta["series"] = {**holder["plan"], "winner": meta["winner"], "champ_after": st["champ"], "streak_after": st["streak"], "rematch_next": st["rematch"]}
        if a.series_out:
            Path(a.series_out).write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
