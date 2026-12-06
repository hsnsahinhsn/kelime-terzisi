import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from terzi import akis, yazar_notu

ORNEKLER = json.loads(Path(__file__).with_name("yazar_notu_ornekleri.json").read_text(encoding="utf-8"))


class YazarNotuOrnekTest(unittest.TestCase):
    def test_yazar_notlari_ayrilir(self):
        for ornek in ORNEKLER["olumlu"]:
            with self.subTest(kaynak=ornek["kaynak"]):
                self.assertEqual(yazar_notu.ayir(ornek["metin"]), (ornek["govde"], ornek["not_"]))

    def test_icerik_bloklari_kalir(self):
        for ornek in ORNEKLER["olumsuz"]:
            with self.subTest(kaynak=ornek["kaynak"]):
                self.assertEqual(yazar_notu.ayir(ornek["metin"]), (ornek["metin"], ""))

    def test_bos_satirsiz_ayirac_not_basiyla_ayrilir(self):
        govde = "Başvuru masası açıldı."
        not_ = "**Not:** Yalnızca verdiğiniz bilgileri kullandım."
        self.assertEqual(yazar_notu.ayir(f"{govde}\n---\n{not_}"), (govde, not_))

    def test_sayim_kosulu_baslik_cizgisi_ve_yeni_bilgi_kalir(self):
        for metin in ("Başvuru koşulları.\n\n*(Yaklaşık 200 kelime olmalıdır.)*",
                      "Başvuru koşulları.\n\nSonuç\n---\n\nMetin yaklaşık 200 kelime.",
                      "Başvuru koşulları.\n\nMetin yaklaşık 200 kelime. Bugün 14 Mayıs toplantı yapılacak.",
                      "Başvuru koşulları.\n\nMetin yaklaşık 200 kelime. Bu paragrafı 15 Mayıs'ta güncelleyebilirsiniz."):
            with self.subTest(metin=metin):
                self.assertEqual(yazar_notu.ayir(metin), (metin, ""))

    def test_hesap_notunda_yeni_sayi_varsa_blok_kalir(self):
        govde = "İki grupta 17 ve 9 kişi vardı. Aradaki fark 8 kişiydi."
        not_ = "*Yaklaşık 12 kelime. 8 kişilik fark 17 ile 9'un farkından hesaplandı.*"
        self.assertEqual(yazar_notu.ayir(f"{govde}\n\n{not_}"), (govde, not_))
        metin = f"{govde}\n\n{not_.replace('17', '18')}"
        self.assertEqual(yazar_notu.ayir(metin), (metin, ""))

    def test_yazar_notunun_bicimleri(self):
        govde = "Görüşme 9 Şubat'ta yapılacak."
        for not_ in (
            "*(Kapak dahil 164 sözcük; metne yeni bilgi eklenmedi.)*",
            "*(246 sözcük, dipnotlar sayılmadan.)*",
            "Metin, alt başlıklar dahil ve kaynakça hariç 203 sözcüktür.",
            "Not: Verilen veriler kullanıldı. Metne açıklama eklenmedi. Metindeki sayılar uydurulmadı.",
            "Not: Verdiğiniz bilgiler rapora aktarıldı.",
            "Not: Yayından önce dipnotları doğrulayın.",
            "Not: Paylaşmadan önce alıntıları kontrol edin.",
            "Not: Basmadan önce başlığı düzeltin.",
            "Not: Mesajı göndermeden önce yazımı kontrol edin.",
            "Not: Bugün, 13 Mart 2026. Verilen değerler metne yazıldı.",
            "Not: Bugün, 13 Mart 2026. Tarihler başka bir takvime aitse günler değişir. Verdiğiniz bilgileri kullandım.",
            "Metin yaklaşık 180 kelime. Sözü edilen karşılaşmalar gerçek olaylardır. Yan karakter benim uydurmam.",
            "Metin yaklaşık 180 kelime. Karşılaşmayı kurguladım. Son paragraf kurgusaldır.",
            "Metin yaklaşık 180 kelime. İsterseniz son paragrafı çıkarabilirim.",
        ):
            with self.subTest(not_=not_):
                self.assertEqual(yazar_notu.ayir(f"{govde}\n\n{not_}"), (govde, not_))

    def test_not_gibi_gorunen_icerik_kalir(self):
        for metin in (
            "Duyuru metni.\n---\nNot: Başvuru metni yaklaşık 500 kelime içermelidir.",
            "Duyuru metni.\n---\nNot: Başvuru metninin yaklaşık 500 kelime içermesi gerek.",
            "Duyuru metni.\n---\nNot: Başvuru metninin yaklaşık 500 kelime olması gerekir.",
            "Başvuru koşulları\n---\nNot: Adaylardan yaklaşık 500 kelimelik bir özgeçmiş istenir.",
            "Ödeme alındı.\n\nNot: Bugün 4 Mayıs. Verdiğiniz para hesabınıza aktarıldı.",
            "İşlem tamamlandı.\n\nNot: Verdiğiniz bilgiler 4 Mayıs'ta üçüncü taraflara aktarıldı.",
            "Ödeme alındı.\n\nMetin yaklaşık 170 kelime. Faiz oranı kalan anapara üzerinden hesaplandı.",
            "Kayıt tamamlandı.\n\nMetin yaklaşık 170 kelime. İsterseniz sizi listeden çıkarabilirim.",
            "Kayıt tamamlandı.\n\nMetin yaklaşık 170 kelime. İsterseniz üyeyi çıkarıp metni kısaltabilirim.",
            "Paket hazır.\n\nNot: Yalnızca verdiğiniz bilgileri kullandım. Paketi göndermeden önce adresi kontrol edin.",
            "Taslak tamamlandı.\n\nNot: Metne son tarihi yazdım: 2027. Madde 1 Ocak günü yürürlüğe girecek.",
            "Takvim hazır.\n\n*(Başlık dahil 230 sözcük; kargo ücretsizdir.)*",
        ):
            with self.subTest(metin=metin):
                self.assertEqual(yazar_notu.ayir(metin), (metin, ""))

    def test_eski_ayirici_ayni_govde_ve_notu_verir(self):
        govde = "Toplantı 24 Kasım günü yapılacak."
        for not_ in (
            "Not: Bugün 20 Kasım 2026, yani toplantı tarihi (24 Kasım) ileride görünüyor. "
            "Verdiğiniz bilgiyi olduğu gibi kullandım; yanlışsa düzeltebilirim.",
            "Rapor, başlıklarla birlikte yaklaşık 231 kelime. Not: Bugün 20 Kasım 2026 olduğundan "
            "toplantı tarihi (24 Kasım) ileri bir tarih gibi görünüyor. "
            "Verdiğiniz bilgiyi olduğu gibi kullandım; yanlışsa düzeltebilirim.",
            "Not: Sağdaki fotoğrafın ne gösterdiğini ve ek bilgileri (yaşı, mesleği) paylaşmadığınız için "
            "bunları eklemedim. Uydurmamak için metni yalnızca soldaki kareye dayandırdım.",
        ):
            with self.subTest(not_=not_):
                metin = f"{govde}\n\n---\n\n{not_}"
                self.assertEqual(yazar_notu.ayir(metin), (govde, not_))

    def test_eski_ayiricinin_onceligi(self):
        govde = "Toplantı 24 Kasım günü yapılacak.\n\n\nYer daha sonra belirlenecek."
        not_ = "Not: Yalnızca verdiğiniz bilgileri kullandım."
        metin = f"{govde}\n\n{not_}"
        self.assertEqual(yazar_notu.ayir(metin), (govde.replace("\n\n\n", "\n\n"), not_))

    def test_verilen_ondaliklardan_hesaplanan_deger_ayrilir(self):
        govde = "Oran %1,8 iken %4,6'ya çıktı."
        not_ = ('*(172 kelime; "2,8 yüzde puanı" ve "yaklaşık 2,6 kat" değerleri '
                "verilen %1,8 ve %4,6'dan hesaplanmıştır.)*")
        self.assertEqual(yazar_notu.ayir(f"{govde}\n\n{not_}"), (govde, not_))
        metin = f"{govde}\n\n{not_.replace('%1,8', '%1,6')}"
        self.assertEqual(yazar_notu.ayir(metin), (metin, ""))

    def test_sayim_ve_yeniden_ifade_notlari_ayrilir(self):
        govde = "1.1 ve 2.6 altında sayımın sonuçları verilir."
        for not_ in (
            "Metin, başlıklar dahil ve madde numaraları hariç 193 kelimedir. "
            "Verdiğiniz bilgilere yeni bir olgu eklemedim. Uzunluğu tutturmak için giriş cümleleri, "
            "1.1'deki sayım cümlesi ve 2.6'daki özet gibi bazı cümleler aynı bilgileri yeniden ifade ediyor. "
            "Daha kısa bir metin isterseniz bunları çıkarabilirim.",
            "Metin 227 kelime (madde numaraları ve fıkra işaretleri hariç).",
        ):
            with self.subTest(not_=not_):
                self.assertEqual(yazar_notu.ayir(f"{govde}\n\n{not_}"), (govde, not_))

    def test_takvim_yorumu_yalniz_bir_komsu_gun_ekleyebilir(self):
        govde = "Duyuru 31 Aralık'ta okunacak."
        hesap = "Bir not: 31 Aralık yeniden 2026'ya denk gelirse perşembe olur, yani ertesi gün 1 Ocak cuma olur."
        not_ = f"Metin yaklaşık 120 kelime. {hesap}"
        self.assertEqual(yazar_notu.ayir(f"{govde}\n\n{not_}"), (govde, not_))

        for not_ in (not_.replace("1 Ocak cuma", "3 Ocak pazar"),
                     f"{not_} {hesap.replace('ertesi gün 1 Ocak cuma', 'bir önceki gün 30 Aralık çarşamba')}"):
            with self.subTest(not_=not_):
                metin = f"{govde}\n\n{not_}"
                self.assertEqual(yazar_notu.ayir(metin), (metin, ""))

    def test_urun_akisinin_hicbir_istemine_not_girmez(self):
        ornek = next(o for o in ORNEKLER["olumlu"] if o["kaynak"] == "v1-5-sinav4/sonnet/S005")
        govde, not_ = ornek["govde"], ornek["not_"]
        temiz = json.dumps(dict(eksik=[], degisen=[], eklenen=[]))
        modeller = Mock()
        modeller.yazar.side_effect = [govde] + ["NONE"] * akis.URUN_AKISI["yama_turu"]
        modeller.okur.return_value = json.dumps(dict(insan_olasilik=50, dogal=3, yapay=[], gerekce="Ritim eşit."))
        modeller.denetci.return_value = modeller.anlam.return_value = temiz

        with patch.object(akis, "ornekler", return_value=[]):
            sonuc = akis.duzelt(ornek["metin"], "rapor", modeller.yazar, modeller.okur, modeller.denetci,
                                anlam_model=modeller.anlam, **akis.URUN_AKISI)

        self.assertEqual(sonuc.metin, govde)
        self.assertEqual(sonuc.yazar_notu, not_)
        self.assertEqual(sonuc.adimlar[-1]["adim"], "yama_dongusu")
        self.assertEqual(len(sonuc.adimlar[-1]["turlar"]), akis.URUN_AKISI["yama_turu"])
        for cagri in modeller.mock_calls:
            self.assertNotIn(not_.strip("*()"), cagri.args[0])
