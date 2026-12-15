# FlagClashSim otomatik Shorts

- `studio.html` — Country Battle Studio (tüm modlar)
- `gen_short.py` — Studio'yu başsız Chrome'da açar, rastgele mod/harita/kazanan seçer (her 5 videoda bir Türkiye/Osmanlı kazanır; %15 ihtimalle izleyicisi çok olan bir ülke — Endonezya, Brezilya, Vietnam… — kazanır), videoyu dışa aktarır, sesi AAC'ye çevirir
- `run_short.sh` — üretir, videoyu `media` dalına koyar, YouTube'a yükleme için herkese açık `video_url` verir

`media` dalı her çalışmada tek commit olarak üzerine yazılır; yüklemeden sonra silinir.

Yeni arcade modları (Aralık 2026): `weapons` (silahlı top düellosu — her vuruşta silah güçlenir), `escape` (dönen halkalardan ilk çıkan kazanır, zıplamalar melodi çalar), `plinko` (her tur en düşük kutuya düşen elenir), `buckets` (380 top gökten sağanak halinde yağar, kovasında en çok top olan ülke kazanır), `swarm` (klon savaşı: her duvar çarpması +1 top, farklı ülkeler çarpışınca patlar). Test için: `python3 gen_short.py --out out --mode weapons`.

`horde` (16 Aralık 2026, trend "1 vs 100,000"): ilk ülke tek top (×20 güç, her patlatmada +0,6), ikinci ülke üstünde sayı yazan yığınlardan oluşan ordu (10.000 / 50.000 / 100.000). Kahraman bir yığını patlatınca yığın ÷ güç kadar can kaybeder; yığınlar 22. saniyeye kadar duvara her çarptığında %12 büyür, sonra arena daralır. Test: `python3 gen_short.py --out out --mode horde`.

Mod payları: 13–27 Aralık 2026 test dönemi boyunca tüm modlar eşit (gen_short.py `ALL_MODES`). Sonra izlenmelere göre yeniden ağırlıklandırılacak.

Tüm modlarda video son 0,6 saniyede ilk kareye geçer (Shorts döngüsü dikişsiz olsun).
