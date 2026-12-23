"""Yazarken koruma istemi: insan örnekleri ve uydurma yasağı (python3 -m terzi yazim)."""

import contextlib
import io
import os
import shlex
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from terzi import __main__ as cli, akis, yazim
from terzi.kural import TURLER


class YazimTest(unittest.TestCase):
    def test_orneksiz_bos(self):
        self.assertEqual(yazim.istem([]), "")

    def test_ornekler_ve_kural_sirayla(self):
        metin = yazim.istem([" Birinci örnek. ", "İkinci örnek."])
        self.assertTrue(metin.startswith(yazim.GIRIS + yazim.ORNEK_GIRISI + "Örnek 1:\nBirinci örnek.\n\nÖrnek 2:\n"))
        self.assertTrue(metin.endswith("\n\n" + yazim.KILIT))

    def test_olculen_istem_degismez(self):
        """Beklenen metin sınavlarda ölçülen istemdir. İstem bilerek değişirse yeni ölçüm gerekir."""
        beklenen = (
            "Türkçe metin yazarken aşağıdaki insan yazısı örneklerine bak.\n\n"
            "Bu türde insanların yazdığı kısa örnekler. Konularını ve sözlerini alma; yalnız cümle kuruluşunu, "
            "ritmi ve kelime seçimini örnek al. Örneklerdeki yazım hatalarını alma:\n\n"
            "Örnek 1:\nBir örnek.\n\n"
            "Örnek 2:\nİkinci örnek.\n\n"
            "Örnekler yalnız üslup içindir; içerik görevden gelir. Görevin vermediği bir tarih, gün, son gün, "
            "süre, sayı, ad, yer, koşul, onay, söz ya da kural ekleme; metin insan yazısı gibi görünsün diye "
            "somut ayrıntı uydurma. Görevdeki her bilgiyi kapsamını değiştirmeden aktar: kim, neyi, ne zaman ve "
            "hangi koşulda yapacak, aynen kalsın; bir bilgiyi daraltma, genişletme ya da başka bir bilgiye "
            "bağlama."
        )
        self.assertEqual(yazim.istem(["Bir örnek.", "İkinci örnek."]), beklenen)

    def test_secim_konuya_ya_da_ture_bagli(self):
        with patch.object(akis, "ornekler", return_value=["Bir örnek."]) as orn:
            yazim.yazim_istemi("eposta", "  Toplantı notu  ")
            yazim.yazim_istemi("haber")
        self.assertEqual([c.args for c in orn.call_args_list], [("Toplantı notu", "eposta"), ("haber", "haber")])

    def _cli(self, *argv):
        cikti, hata = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(hata):
            kod = cli.main(["yazim", *argv])
        return kod, cikti.getvalue(), hata.getvalue()

    def test_komut_istemi_yazar(self):
        with patch.object(akis, "ornekler", return_value=["Bir örnek."]):
            kod, cikti, hata = self._cli("--tur", "haber", "--konu", "Köprü açıldı")
        self.assertEqual((kod, hata), (0, ""))
        self.assertEqual(cikti, yazim.istem(["Bir örnek."]) + "\n")

    def test_yaz_duzelt_turlerinde_sonraki_adimi_standart_hataya_yazar(self):
        self.assertEqual(akis.YAZ_DUZELT_TURLERI, {"ajan", "akademik", "ansiklopedik", "blog", "eposta", "kurumsal",
                                                   "rapor", "sosyal", "teknik"})
        for tur in sorted(TURLER):
            with self.subTest(tur=tur), patch.object(akis, "ornekler", return_value=["Bir örnek."]), \
                    patch.dict(os.environ):
                os.environ.pop("KT_KOMUT", None)
                kod, cikti, hata = self._cli("--tur", tur)
                self.assertEqual(kod, 0)
                self.assertEqual(cikti, yazim.istem(["Bir örnek."]) + "\n")  # ölçülen istem değişmez
                if tur in akis.YAZ_DUZELT_TURLERI:
                    self.assertIn(f"python3 -m terzi duzelt TASLAK.md --tur {tur} --yardimli > METIN.md", hata)
                    self.assertIn("METIN.md dosyasını görevle ve taslakla karşılaştır", hata)
                else:
                    self.assertEqual(hata, "")

    def test_sonraki_adim_beceri_betiginin_yolunu_yazar(self):
        with patch.dict(os.environ, KT_KOMUT="bash /a/terzi.sh"):
            self.assertIn("  bash /a/terzi.sh duzelt TASLAK.md --tur rapor --yardimli > METIN.md\n",
                          yazim.teslim_adimi("rapor"))

    def test_beceri_betigi_calisan_komutu_yazar(self):
        betik = Path(__file__).resolve().parent.parent / "skills" / "kelime-terzisi" / "terzi.sh"
        with tempfile.TemporaryDirectory() as bos:
            r = subprocess.run(["bash", str(betik), "yazim", "--tur", "rapor"], cwd=bos, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.startswith(yazim.GIRIS))
        self.assertIn(f"bash {shlex.quote(str(betik))} duzelt TASLAK.md --tur rapor --yardimli > METIN.md", r.stderr)

    def test_havuzsuz_gundelikte_iki_uyari_da_yazilir(self):
        for tur in ("ajan", "eposta"):
            with self.subTest(tur=tur), patch.object(akis, "ornekler", return_value=[]), \
                    patch.object(akis, "gundelik_havuz", return_value=None):
                kod, cikti, hata = self._cli("--tur", tur)
            self.assertEqual((kod, cikti), (0, ""))
            self.assertIn("python3 -m terzi havuz", hata)
            self.assertIn(f"duzelt TASLAK.md --tur {tur} --yardimli > METIN.md", hata)

    def test_orneksiz_yazilan_yalin_tur_uzun_yola_yonlendirilmez(self):
        for tur in ("akademik", "blog", "sosyal", "teknik"):
            with self.subTest(tur=tur), patch.object(akis, "ornekler", return_value=[]), \
                    patch.object(akis, "gundelik_havuz", return_value=None):
                kod, cikti, hata = self._cli("--tur", tur)
            self.assertEqual((kod, cikti), (0, ""))
            self.assertIn("örne", hata)
            self.assertNotIn("duzelt", hata)

    def test_komut_orneksiz_turde_uyarir(self):
        with patch.object(akis, "ornekler", return_value=[]):
            kod, cikti, hata = self._cli("--tur", "rapor")
        self.assertEqual((kod, cikti), (0, ""))
        self.assertIn("rapor türünde insan örneği yok", hata)

    def test_komut_havuzsuz_gundelikte_indirmeyi_soyler(self):
        with patch.object(akis, "ornekler", return_value=[]), patch.object(akis, "gundelik_havuz", return_value=None):
            kod, cikti, hata = self._cli("--tur", "blog")
        self.assertEqual((kod, cikti), (0, ""))
        self.assertIn("python3 -m terzi havuz", hata)

    def test_komut_yarim_havuzda_indirmeyi_soyler(self):
        with tempfile.TemporaryDirectory() as kok:
            with patch.object(akis, "ornekler", return_value=[]), \
                    patch.object(akis, "gundelik_havuz", return_value=Path(kok)):
                kod, cikti, hata = self._cli("--tur", "blog")
        self.assertEqual((kod, cikti), (0, ""))
        self.assertIn("python3 -m terzi havuz", hata)

    def test_komut_bozuk_utf8_de_durur(self):
        with patch.object(akis, "ornekler", side_effect=UnicodeDecodeError("utf-8", b"\xff", 0, 1, "geçersiz")):
            kod, cikti, hata = self._cli("--tur", "blog")
        self.assertEqual((kod, cikti), (1, ""))
        self.assertIn("utf-8", hata)

    def test_komut_bozuk_havuzda_durur(self):
        with patch.object(akis, "ornekler", side_effect=akis.AkisHatasi("örnek satırı bozuk")):
            kod, cikti, hata = self._cli("--tur", "blog")
        self.assertEqual((kod, cikti), (1, ""))
        self.assertIn("örnek satırı bozuk", hata)


if __name__ == "__main__":
    unittest.main()
