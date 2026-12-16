# FlagClashSim otomatik Shorts

- `studio.html` — Country Battle Studio (tüm modlar)
- `gen_short.py` — Studio'yu başsız Chrome'da açar, rastgele mod/harita/kazanan seçer (her 5 videoda bir Türkiye/Osmanlı kazanır; %15 ihtimalle izleyicisi çok olan bir ülke — Endonezya, Brezilya, Vietnam… — kazanır), videoyu dışa aktarır, sesi AAC'ye çevirir
- `run_short.sh` — üretir, videoyu `media` dalına koyar, YouTube'a yükleme için herkese açık `video_url` verir

`media` dalı her çalışmada tek commit olarak üzerine yazılır; yüklemeden sonra silinir.

Yeni arcade modları (Aralık 2026): `weapons` (silahlı top düellosu — her vuruşta silah güçlenir), `escape` (dönen halkalardan ilk çıkan kazanır, zıplamalar melodi çalar), `plinko` (her tur en düşük kutuya düşen elenir), `buckets` (380 top gökten sağanak halinde yağar, kovasında en çok top olan ülke kazanır), `swarm` (klon savaşı: her duvar çarpması +1 top, farklı ülkeler çarpışınca patlar). Test için: `python3 gen_short.py --out out --mode weapons`.

`horde` (16 Aralık 2026, trend "1 vs 100,000"): ilk ülke tek top (×20 güç, her patlatmada +0,6), ikinci ülke üstünde sayı yazan yığınlardan oluşan ordu (10.000 / 50.000 / 100.000). Kahraman bir yığını patlatınca yığın ÷ güç kadar can kaybeder; yığınlar 22. saniyeye kadar duvara her çarptığında %12 büyür, sonra arena daralır. Test: `python3 gen_short.py --out out --mode horde`.

`rps` (17 Aralık 2026, taş-kâğıt-makas / su-ateş-çimen): her tür (25/35/50 adet) avına koşar, avcısından kaçar; avına değen onu kendi türüne çevirir, son kalan tür kazanır. Ülke yok → Türkiye/izleyici kazandırma videolarında çıkmaz. Üretici gerçek comeback'leri seçer (kazanan 1'e kadar düşmüş olsun). Test: `python3 gen_short.py --out out --mode rps`.

`merge` (17 Aralık 2026, "Will it merge into the FINAL FORM?"): huniden küçük ülke topları düşer, aynı iki ülke bir üst ülkeye birleşir (8 basamak, küçükten büyüğe), sonuncusu Final Form. Türkiye kazanır = Final Form Türkiye; izleyici ülkesi de Final Form olabilir. Test: `python3 gen_short.py --out out --mode merge`.

Flashback hook (rps, merge, swarm, horde): video kazananın en zor anıyla açılır ("1 vs 104 · last paper standing" / "ALMOST FULL ⚠️"), "HOW DID IT GET HERE?" ile ~1,3 sn geri sarılır, sonra maç baştan oynar ve o ana gelince "👀 1 vs 104…" çıkar. Hook her zaman aynı maçtan gelir ve sadece gerçek comeback varsa açılır (gösterilen taraf sonunda gerçekten kazanır). Kapak = hook karesi. Kapatmak için: Studio'da "⏪ Flashback hook" anahtarı ya da ayarlarda `hook: false`. meta.json'da `hook` alanı.

Mod payları: 13–27 Aralık 2026 test dönemi boyunca tüm modlar eşit (gen_short.py `ALL_MODES`). Sonra izlenmelere göre yeniden ağırlıklandırılacak.

Tüm modlarda video son 0,6 saniyede ilk kareye geçer (Shorts döngüsü dikişsiz olsun).
