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

`conquest` — Voronoi Conquest serisi (17 Aralık 2026, Instagram'daki "CRIMSON vs MAGENTA" formatı): mozaik hücreli harita iki ülke arasında bölünür. Her ülkenin yetenek şeklinde bir dövüşçüsü var (içi bayrak) ve lazer atar; lazerin geçtiği hücreler onun olur. Yetenekler: RICOCHET (her isabette lazer uzar, duvardan seker), SPLITTER (her 2 isabette +1 dövüşçü), RAPID (her isabette daha hızlı ateş), BOMBER (her isabette patlama büyür). 3+ hücre alan atış = isabet. 70 maçlık testle dengelendi (her yetenek %40-60 kazanıyor). Üstte kartlar + halat çekme barı (HALF), altta "WHO WINS? A OR B?". Haritanın %88'ini alan kilitler; 26. saniyeden sonra kilit eşiği 44. saniyede %60'a iner, süre bitince çoğunluk kazanır. Comeback hook'u: "30% LEFT · X was almost wiped out" (10. saniyeden sonra). Daha epik sürüm (17 Aralık 2026 gece): hızlı dövüşçüler ve sık ateş, kalın parlayan lazerler, her vuruşta patlama/kıvılcım, büyük alımlarda ekran sarsıntısı, rakip dövüşçüler çarpışınca "CLASH!" patlaması. Payı %28'in altına düşen taraf "🔥 RAGE MODE"a girer (daha hızlı ateş, +110px lazer, her lazer patlamayla biter; %42'yi geçince biter). Üretici comeback'siz maçı neredeyse hiç seçmez. Hücre sayısı tek (165), beraberlik olmaz.
- Seri (FIGHT #N): her akşam 21:00 videosu (20:00-22:59 arası çalışma) bir seri dövüşüdür; diğer saatlerde normal rastgele mod. Kazanan şampiyon kalır (👑, galibiyet serisi). Normal dövüşü kaybeden bir sonraki dövüşe +1 BUFF ile rövanşa gelir (her BUFF = 3 isabetlik güçle başlar); rövanştan sonra hep yeni rakip gelir (önce sıra listesi, yoksa izleyici ülkeleri / rastgele). Her ülkenin yeteneği kalıcıdır (karakter).
- Durum depodaki `series` dalında `series.json` (run_short.sh okur/yazar). Yönetim: `python3 series_tool.py show`, `python3 series_tool.py queue BR ID` (yorumlarda istenen ülkeleri sıraya ekle), `python3 series_tool.py rematch GR`, `python3 series_tool.py reset`.
- Test: `python3 gen_short.py --out out --series yes --series-state s.json --series-out s2.json`.

Mod payları: 13–27 Aralık 2026 test dönemi boyunca tüm modlar eşit (gen_short.py `ALL_MODES`). Sonra izlenmelere göre yeniden ağırlıklandırılacak.

Tüm modlarda video son 0,6 saniyede ilk kareye geçer (Shorts döngüsü dikişsiz olsun).
