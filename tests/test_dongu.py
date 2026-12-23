import json
import unittest
from unittest.mock import Mock, call, patch

from terzi import akis, dongu

KAYNAK = "Toplantı salı günü saat üçte başlayacak. Gelemeyen bize yazsın."
METIN = "Toplantı salı üçte. Gelemeyen yazsın.\n"
TEMIZ = json.dumps(dict(eksik=[], degisen=[], eklenen=[]))


def yama(*parcalar, atla=()):
    return json.dumps(dict(atlananlar=[dict(sorun=n, neden="aynı", alinti="x") for n in atla],
                           yamalar=[dict(sorun=n, eski=e, yeni=y) for n, e, y in parcalar]), ensure_ascii=False)


class DonguTest(unittest.TestCase):
    def test_istemler_ve_ornekler(self):
        blok = dongu.ornek_blogu()
        self.assertTrue(blok.startswith("MAJOR changes a strict checker found in other texts (edit | source):\nERR MAJOR | "))
        self.assertEqual(blok.count("\nERR MAJOR | "), 16)
        self.assertEqual(blok.count("\nERR MINOR | "), 8)
        ist = dongu.denetim_istemi(f"\n{KAYNAK}\n", METIN)
        self.assertIn(blok, ist)
        self.assertTrue(ist.endswith(f"SOURCE:\n{KAYNAK}\n\nEDIT:\n{METIN.strip()}"))
        y = dongu.yama_istemi("eposta", [("salı üçte", "salı günü saat üçte")], ["Bir örnek.\n"], KAYNAK, METIN)
        self.assertIn("1. Yeniden yazılmışta: «salı üçte». Kaynakta: «salı günü saat üçte». Sorun:", y)
        self.assertIn("Örnek 1:\nBir örnek.\n\nKaynak metin:", y)
        self.assertIn('{"atlananlar": [{"sorun": 2', y)
        self.assertIn("(Bu tür için örnek yok.)", dongu.yama_istemi("rapor", [("a", "b")], [], KAYNAK, METIN))

    def test_bulgular(self):
        self.assertEqual(dongu.bulgular("NONE"), [])
        self.assertEqual(dongu.bulgular("ERR MAJOR | “salı üçte” | salı günü\n- ERR MINOR | `a` | b"),
                         [("MAJOR", "salı üçte", "salı günü"), ("MINOR", "a", "b")])

    def test_yarim_satir_sonrakini_yutmaz_ve_duz_yazi_temiz_sayilmaz(self):
        self.assertEqual(dongu.bulgular("ERR MAJOR | a |\nERR MINOR | b | c"), [("MINOR", "b", "c")])
        self.assertEqual(dongu.denetle(Mock(side_effect=["Hiç sorun görmedim.", "NONE"]), KAYNAK, METIN), [])
        with self.assertRaises(dongu.DonguHatasi):
            dongu.denetle(Mock(side_effect=["Sorun yok.", "Gerçekten yok."]), KAYNAK, METIN)

    def test_gecersiz_numara_uygulanmaz_eksik_bulgu_yinelenir(self):
        ilk = yama((99, "Gelemeyen", "Katılamayan"))
        ikinci = yama((99, "Gelemeyen", "Katılamayan"), (1, "salı üçte", "salı günü üçte"))
        cagir = Mock(side_effect=["ERR MAJOR | salı üçte | salı günü", ilk, ikinci])
        metin, turlar = dongu.calistir(KAYNAK, METIN, "eposta", cagir, [], tur_sayisi=1)
        self.assertEqual(metin, "Toplantı salı günü üçte. Gelemeyen yazsın.\n")
        self.assertEqual(turlar[0]["hesap"], dict(gecersiz=1, eksik=[]))
        cagir = Mock(side_effect=["ERR MAJOR | salı üçte | salı günü", yama(), yama()])
        metin, turlar = dongu.calistir(KAYNAK, METIN, "eposta", cagir, [], tur_sayisi=1)
        self.assertEqual((metin, turlar[0]["hesap"]), (METIN, dict(gecersiz=0, eksik=[1])))

    def test_ortusen_gecis_iki_kez_sayilir(self):
        metin, uyg, atl = dongu.yama_uygula("ha ha ha", [dict(eski="ha ha", yeni="x")])
        self.assertEqual((metin, uyg, atl[0]["neden"]), ("ha ha ha", [], "metinde 2 kez"))

    def test_uc_tur_yalniz_agir_yamanir(self):
        cagir = Mock(side_effect=[
            "ERR MAJOR | salı üçte | salı günü saat üçte\nERR MINOR | yazsın | bize yazsın",
            yama((1, "salı üçte", "salı günü saat üçte")),
            "NONE",
            "ERR MINOR | x | y",
        ])
        metin, turlar = dongu.calistir(KAYNAK, METIN, "eposta", cagir, ["Örnek."])
        self.assertEqual(metin, "Toplantı salı günü saat üçte. Gelemeyen yazsın.\n")
        self.assertEqual(cagir.call_count, 4)
        self.assertEqual(cagir.call_args_list[1], call(dongu.yama_istemi(
            "eposta", [("salı üçte", "salı günü saat üçte")], ["Örnek."], KAYNAK, METIN)))
        self.assertEqual(cagir.call_args_list[2], call(dongu.denetim_istemi(KAYNAK, metin)))
        self.assertEqual([(t["agir"], t["uygulanan"]) for t in turlar], [(1, 1), (0, 0), (0, 0)])
        self.assertEqual(turlar[0]["atla_gerekce"], [])

    def test_atlanan_ve_bozuk_json(self):
        cagir = Mock(side_effect=["ERR MAJOR | salı | salı günü\nERR MAJOR | yazsın | bize yazsın", "bozuk",
                                  yama((2, "yazsın", "bize yazsın"), atla=(1,))])
        metin, turlar = dongu.calistir(KAYNAK, METIN, "eposta", cagir, [], tur_sayisi=1)
        self.assertEqual(metin, "Toplantı salı üçte. Gelemeyen bize yazsın.\n")
        self.assertEqual([x["sorun"] for x in turlar[0]["atla_gerekce"]], [1])
        with self.assertRaises(ValueError):
            dongu.calistir(KAYNAK, METIN, "eposta", Mock(side_effect=["ERR MAJOR | a | b", "x", "y"]), [], tur_sayisi=1)

    def test_cok_kisalan_yama_durur(self):
        cagir = Mock(side_effect=["ERR MAJOR | Toplantı salı üçte. Gelemeyen yazsın. | x", yama((1, "Toplantı salı üçte. Gelemeyen yazsın.", "Tamam."))])
        with self.assertRaises(dongu.DonguHatasi):
            dongu.calistir(KAYNAK, "Toplantı salı üçte. Gelemeyen yazsın.\n", "eposta", cagir, [], tur_sayisi=1)


class AkisDonguTest(unittest.TestCase):
    BULGU = "ERR MAJOR | salı üçte | salı günü saat üçte\nERR MAJOR | yazsın | bize yazsın\nERR MINOR | x | y"

    def acik(self, *yanitlar, tur_sayisi=1):
        """Döngüyü ve ardından açık bulgu denetimini çalıştırır: (metin, açıklar, son denetim kaydı, çağrı sayısı)."""
        cagir = Mock(side_effect=yanitlar)
        metin, turlar = dongu.calistir(KAYNAK, METIN, "eposta", cagir, [], tur_sayisi=tur_sayisi)
        return metin, *dongu.acik_bulgular(KAYNAK, metin, "eposta", cagir, [], turlar), cagir.call_count

    def test_acik_bulgu_yoksa_ek_cagri_yok(self):
        self.assertEqual(self.acik("NONE"), (METIN, [], None, 1))
        self.assertEqual(self.acik(self.BULGU, yama(atla=(1, 2)))[1:], ([], None, 2))  # gerekçeyle atlanan kapalıdır

    def test_son_turda_yanitsiz_ve_uygulanamayan_bulgu_aciktir(self):
        yanit = yama((1, "metinde olmayan söz", "salı günü saat üçte"))
        metin, acik, kayit, _ = self.acik(self.BULGU, yanit, yanit)
        self.assertEqual((metin, kayit), (METIN, None))
        self.assertEqual(acik, [
            dict(duzeltmede="salı üçte", kaynakta="salı günü saat üçte",
                 oneri=dict(eski="metinde olmayan söz", yeni="salı günü saat üçte")),
            dict(duzeltmede="yazsın", kaynakta="bize yazsın", oneri=None)])

    def test_son_turun_yamasi_yeniden_denetlenir_metin_degismez(self):
        ilk = (self.BULGU, yama((1, "salı üçte", "salı günü saat üçte"), atla=(2,)))
        yamali = "Toplantı salı günü saat üçte. Gelemeyen yazsın.\n"
        metin, acik, kayit, cagri = self.acik(*ilk, "NONE")
        self.assertEqual((metin, acik, kayit["agir"], cagri), (yamali, [], 0, 3))
        kalan = "ERR MAJOR | Gelemeyen yazsın | Gelemeyen bize yazsın"
        metin, acik, kayit, cagri = self.acik(*ilk, kalan, yama((1, "yazsın", "bize yazsın")))
        self.assertEqual((metin, kayit["agir"], cagri), (yamali, 1, 4))  # öneri metne işlenmez, yalnız bildirilir
        self.assertEqual(acik, [dict(duzeltmede="Gelemeyen yazsın", kaynakta="Gelemeyen bize yazsın",
                                     oneri=dict(eski="yazsın", yeni="bize yazsın"))])
        self.assertEqual(self.acik(*ilk, kalan, yama(atla=(1,)))[1], [])
        self.assertEqual(self.acik(*ilk, kalan, "bozuk", "yine bozuk")[1],
                         [dict(duzeltmede="Gelemeyen yazsın", kaynakta="Gelemeyen bize yazsın", oneri=None)])

    def test_son_turda_onarilamayan_bulgu_yeni_denetimde_anilmasa_da_aciktir(self):
        yanit = yama((1, "salı üçte", "salı günü saat üçte"), (2, "olmayan söz", "bize yazsın"))
        oneri = dict(eski="olmayan söz", yeni="bize yazsın")
        self.assertEqual(self.acik(self.BULGU, yanit, "NONE")[1],
                         [dict(duzeltmede="yazsın", kaynakta="bize yazsın", oneri=oneri)])
        # yeni denetim aynı sözü anıp yamacı gerekçeyle atladıysa kapanır; iki kez de yazılmaz
        kalan = "ERR MAJOR | Gelemeyen yazsın | Gelemeyen bize yazsın"
        self.assertEqual(self.acik(self.BULGU, yanit, kalan, yama(atla=(1,)))[1], [])
        self.assertEqual(len(self.acik(self.BULGU, yanit, kalan, yama((1, "yazsın", "bize yazsın")))[1]), 1)
        # sözü öbür yamayla metinden çıkan bulgu için son denetim yeter
        ortusen = yama((1, "salı üçte. Gelemeyen yazsın", "salı günü saat üçte. Gelemeyen haber versin"), (2, "Gelemeyen yazsın", "x"))
        self.assertEqual(self.acik(self.BULGU, ortusen, "NONE")[1], [])

    def test_acik_bulgu_sozu_baska_sozun_parcasi_sayilmaz(self):
        kaynak, metin = "A 12. B 32. C 300.", "A 10. B 30. C 300.\n"
        tur = lambda onarilan: [dict(bulgular=[["MAJOR", "10", "12"], ["MAJOR", "30", "32"]], atla_gerekce=[],
                                     yamalar=[dict(sorun=1, eski="A 10", yeni="A 12"), dict(sorun=2, eski="0", yeni="2")],
                                     onarilan=onarilan, uygulanan=1)]
        cagir = Mock(side_effect=["ERR MAJOR | 300 | 300", yama(atla=(1,))])
        acik, _ = dongu.acik_bulgular(kaynak, metin.replace("A 10", "A 12"), "rapor", cagir, [], tur([1]))
        self.assertEqual([b["duzeltmede"] for b in acik], ["30"])  # "300" hakkındaki atlama "30"u kapatmaz
        for metin, beklenen in (("A 12. B 30MB. C 300.", ["30"]), ("A 12. B 32. C 400.", [])):  # emin değilse uyarır
            acik, _ = dongu.acik_bulgular(kaynak, metin, "rapor", Mock(return_value="NONE"), [], tur([1]))
            self.assertEqual([b["duzeltmede"] for b in acik], beklenen)

    def test_degisiklik_getirmeyen_yama_gerekceli_atlamayi_acmaz(self):
        bos = yama((1, "salı üçte", "salı üçte"), (2, "yazsın", "yazsın"), atla=(1,))
        self.assertEqual(self.acik(self.BULGU, bos)[1], [dict(duzeltmede="yazsın", kaynakta="bize yazsın", oneri=None)])

    def test_akis_acik_bulguyu_dondurur_ve_dongu_hatasini_cevirir(self):
        self.enterContext(patch.object(akis, "ornekler", return_value=[]))
        okur = Mock(return_value=json.dumps(dict(insan_olasilik=80, dogal=5, yapay=[], gerekce="g")))

        def calis(*yanitlar):
            return akis.duzelt(KAYNAK, "eposta", Mock(side_effect=[METIN, *yanitlar]), okur, Mock(return_value=TEMIZ),
                               anlam="yok", yama_turu=1)
        ilk = (self.BULGU, yama((1, "salı üçte", "salı günü saat üçte"), atla=(2,)))
        sonuc = calis(*ilk, "ERR MAJOR | yazsın | bize yazsın", yama((1, "yazsın", "bize yazsın")))
        self.assertEqual(sonuc.metin, "Toplantı salı günü saat üçte. Gelemeyen yazsın.\n")
        self.assertEqual([b["kaynakta"] for b in sonuc.acik_bulgular], ["bize yazsın"])
        self.assertEqual([a["adim"] for a in sonuc.adimlar[-2:]], ["yama_dongusu", "son_denetim"])
        self.assertEqual(calis("NONE").acik_bulgular, [])
        for bozuk in (("Sorun yok.", "Sorun yok."), (self.BULGU, "bozuk", "bozuk"), (*ilk, "Sorun yok.", "Sorun yok.")):
            with self.assertRaisesRegex(akis.AkisHatasi, "son anlam denetimi tamamlanamadı"):
                calis(*bozuk)

    def test_son_okur_ve_yama_dongusu_sirasi(self):
        self.enterContext(patch.object(akis, "ornekler", return_value=["Bir insan örneği."]))
        yazar, okur, denetci = Mock(), Mock(), Mock()
        okur.return_value = json.dumps(dict(insan_olasilik=50, dogal=3, yapay=["Toplantı"], gerekce="Ritim eşit."))
        denetci.return_value = TEMIZ
        yazar.side_effect = ["ilk", "birinci tur", "son tur", "NONE", "NONE"]
        sonuc = akis.duzelt(KAYNAK, "eposta", yazar, okur, denetci, anlam="yok", okur_kilit=False, son_okur=1,
                            son_okur_kaynak=True, yama_turu=2)
        self.assertEqual(sonuc.metin, "son tur")
        self.assertEqual(yazar.call_args_list[2], call(akis.yeniden_istem("birinci tur", "eposta", ["Toplantı"], "Ritim eşit.",
                                                                          kilit=False, kaynak=KAYNAK)))
        self.assertEqual(yazar.call_args_list[3], call(dongu.denetim_istemi(KAYNAK, "son tur")))
        self.assertEqual([x["adim"] for x in sonuc.adimlar], ["ilk_yazim", "bilgi", "okur", "bilgi", "okur", "bilgi", "yama_dongusu"])
        self.assertTrue(sonuc.adimlar[4]["son"] and sonuc.adimlar[4]["kaynak"])
        self.assertEqual(len(sonuc.adimlar[-1]["turlar"]), 2)
        for kotu in (dict(son_okur=-1), dict(yama_turu=1.5)):
            with self.assertRaises(ValueError):
                akis.duzelt(KAYNAK, "eposta", yazar, okur, denetci, **kotu)

    def test_son_okur_yapay_yoksa_bilgi_denetimi_yok(self):
        self.enterContext(patch.object(akis, "ornekler", return_value=[]))
        yazar, okur, denetci = Mock(return_value="ilk"), Mock(), Mock(return_value=TEMIZ)
        okur.side_effect = [json.dumps(dict(insan_olasilik=50, dogal=3, yapay=["x"], gerekce="g")),
                            json.dumps(dict(insan_olasilik=80, dogal=5, yapay=[], gerekce="g"))]
        sonuc = akis.duzelt(KAYNAK, "eposta", yazar, okur, denetci, anlam="yok", son_okur=1)
        self.assertEqual([x["adim"] for x in sonuc.adimlar], ["ilk_yazim", "bilgi", "okur", "bilgi", "okur"])


if __name__ == "__main__":
    unittest.main()
