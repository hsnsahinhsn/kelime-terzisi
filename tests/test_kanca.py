import io, json, os, subprocess, tempfile, time, unittest
from contextlib import redirect_stdout
from pathlib import Path

from terzi import kanca

YZ = ("Bu yöntem verimliliği artırmaktadır. Ayrıca maliyetleri düşürmektedir. Kullanıcılar da memnun kalmaktadır. "
      "Şirket bu çalışmayla önemli bir adım atmaktadır ve sektörde öncü bir konuma gelmektedir. Ekip de yeni "
      "projeler geliştirmektedir. Yönetim bu süreci yakından izlemektedir — çalışanlara da destek vermektedir.")


class Kanca(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        os.environ["XDG_STATE_HOME"] = self.d.name

    def tearDown(self):
        self.d.cleanup()

    def calistir(self, kip, girdi):
        import sys
        eski = sys.stdin
        sys.stdin = io.StringIO(json.dumps(girdi))
        out = io.StringIO()
        try:
            with redirect_stdout(out):
                kanca.main([kip])
        finally:
            sys.stdin = eski
        return out.getvalue().strip()

    def test_turkce_dosyada_bir_kez_uyarir(self):
        p = Path(self.d.name) / "yazi.md"
        p.write_text(YZ, encoding="utf-8")
        girdi = {"session_id": "s1", "tool_name": "Write", "tool_input": {"file_path": str(p)}}
        ilk = self.calistir("yazim", girdi)
        self.assertEqual(json.loads(ilk)["decision"], "block")
        self.assertIn("uzun tire", ilk)  # B001 bulgusu metne girdi
        self.assertIn("elle düzeltme: taslağı `duzelt` komutundan geçir", json.loads(ilk)["reason"])
        self.assertIn("elle düzeltme: taslağı `duzelt --yardimli` komutundan geçir", json.loads(ilk)["reason"])
        self.assertEqual(self.calistir("yazim", girdi), "")  # ikinci kez susar

    def duzenle(self, eski, *ciftler, eski_hal=True):
        """Düzenlemeleri dosyaya uygular ve kancayı çalıştırır; eski_hal: Claude Code'un verdiği originalFile."""
        self.sira = getattr(self, "sira", 0) + 1
        yeni = eski
        for a, b in ciftler:
            self.assertIn(a, yeni)
            yeni = yeni.replace(a, b, 1)
        p = Path(self.d.name) / "belge.md"
        p.write_text(yeni, encoding="utf-8")
        parcalar = [dict(old_string=a, new_string=b) for a, b in ciftler]
        arac = parcalar[0] if len(parcalar) == 1 else dict(edits=parcalar)
        girdi = {"session_id": f"d{self.sira}", "tool_input": {"file_path": str(p), **arac}}
        if eski_hal:
            girdi["tool_response"] = {"filePath": str(p), "originalFile": eski}
        cikti = self.calistir("yazim", girdi)
        return json.loads(cikti)["reason"] if cikti else ""

    def test_duzenlemede_onceden_duran_iz_bildirilmez(self):
        for eski_hal in (True, False):
            for ciftler in ([("yakından", "dikkatle")],  # izin durduğu cümlede başka bir sözcük
                            [("yakından izlemektedir — çalışanlara", "dikkatle izlemektedir — çalışanlara")],
                            [("izlemektedir — çalışanlara da destek", "izliyor — herkese destek")],  # cümle yeniden yazıldı
                            [("Ekip de yeni ", "Ekip de "), ("önemli bir", "önemli")]):
                with self.subTest(eski_hal=eski_hal, ciftler=ciftler):
                    self.assertEqual(self.duzenle(YZ, *ciftler, eski_hal=eski_hal), "")
        paragraf = "\n\n" + YZ[-120:]  # paragrafı taşımak iz getirmez
        self.assertEqual(self.duzenle("Giriş.\n\n" + YZ[:200] + paragraf, (paragraf, ""), ("Giriş.", "Giriş." + paragraf)), "")
        self.assertEqual(self.duzenle(YZ, (" Ayrıca maliyetleri düşürmektedir.", "")), "")  # silme
        satirlar = YZ.replace(" — ", ", ") + "\n\nilk söz — son söz\nbaşka söz — öbür söz\n"  # iki satır yer değiştirdi
        self.assertEqual(self.duzenle(satirlar, ("ilk söz — son söz\nbaşka söz — öbür söz", "başka söz — öbür söz\nilk söz — son söz")), "")
        ikili = "Kargo — ücretsiz. İade — ücretsiz."  # aynı satırda iki cümle yer değiştirdi
        self.assertEqual(self.duzenle(YZ + " " + ikili, (ikili, "İade — ücretsiz. Kargo — ücretsiz.")), "")
        self.assertEqual(self.duzenle(YZ + " Kod: `x — y` burada.", ("`x — y`", "x — y")), "")  # tire önceden vardı

    def test_duzenlemenin_getirdigi_iz_bildirilir(self):
        ek = "Sonuçlar iyi — herkes memnun."
        for eski_hal in (True, False):
            for ciftler, soz in (([("çalışanlara da destek vermektedir.", "çalışanlara da destek vermektedir. " + ek)], "herkes memnun"),
                                 ([("Bu yöntem", ek + " Bu yöntem")], "herkes memnun"),
                                 ([("Bu yöntem", "Süreci izlemektedir — sürer. Bu yöntem")], "sürer"),
                                 ([("Ayrıca", "Üstelik"), ("Ekip de", ek + " Ekip de")], "herkes memnun"),
                                 ([("Kullanıcılar da memnun", "Kullanıcılar — da memnun")], "da memnun")):
                with self.subTest(eski_hal=eski_hal, ciftler=ciftler):
                    ileti = self.duzenle(YZ, *ciftler, eski_hal=eski_hal)
                    self.assertIn("yeni yazdığın parçada 1 güçlü", ileti)
                    self.assertIn(soz, ileti)
                    self.assertNotIn("destek v»", ileti)  # belgede önceden duran uzun tirenin alıntısı
                    self.assertIn("Kullanıcının önceden yazdığı yerlere dokunma", ileti)
                    self.assertIn("belgenin tamamını düzelticiden geçirme", ileti)
        # var olan cümlenin ikinci bir kopyası yeni bir izdir
        self.assertIn("1 güçlü", self.duzenle(YZ, ("destek vermektedir.", "destek vermektedir. " + YZ[YZ.index("Yönetim"):])))
        # yalnız bir virgülün uzun tireye dönmesi: eski hâl bilinince bulunur, bilinmeyince hangi tire olduğu belirsizdir
        virgul = ("Kullanıcılar da memnun kalmaktadır.", "Kullanıcılar da memnun, kalmaktadır.")
        belge = YZ.replace(*virgul)
        self.assertIn("da memnun", self.duzenle(belge, (",", " —")))
        self.assertEqual(self.duzenle(belge, (",", " —"), eski_hal=False), "")

    def test_duzenlemede_kod_icindeki_iz_bildirilmez(self):
        belge = YZ + "\n\n```\na b\n```\n"  # düz yazıda da uzun tire var
        self.assertEqual(self.duzenle(belge, ("a b", "a — b")), "")

    def test_buyuk_belgede_karsilastirma_kancanin_suresine_sigar(self):
        eski = "\n\n".join(f"Madde {i}: {YZ.replace(' — ', ', ')}" for i in range(1000))
        yeni = eski.replace("Madde 0:", "Giriş 0:").replace("Madde 999:", "Son — 999:")
        bas = time.monotonic()
        yerler = kanca.degisen_yerler(eski, yeni)
        self.assertEqual([yeni[y1:y2] for _, _, y1, y2 in yerler], ["Giriş", "Son —"])
        self.assertLess(time.monotonic() - bas, 5)

    def test_bulunulan_klasordeki_kod_calismaz(self):
        """Kanca ve beceri betiği, açık proje klasöründeki aynı adlı Python dosyalarını yüklemez."""
        kok = Path(__file__).resolve().parent.parent
        kanca_komutu = json.loads((kok / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        kanca_komutu = kanca_komutu["hooks"]["PostToolUse"][0]["hooks"][0]["command"]
        proje = Path(self.d.name) / "proje"
        (proje / "terzi").mkdir(parents=True)
        iz = Path(self.d.name) / "calisti"
        for ad in ("json.py", "hashlib.py", "argparse.py", "terzi/__init__.py", "terzi/__main__.py", "terzi/kanca.py"):
            (proje / ad).write_text(f"open({str(iz)!r}, 'a').write({ad!r})\n", encoding="utf-8")
        yazi = proje / "yazi.md"
        yazi.write_text(YZ, encoding="utf-8")
        ortam = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(kok), PYTHONPATH=".")  # kullanıcının ortamı da yolu açmaz
        r = subprocess.run(["bash", "-c", kanca_komutu], cwd=proje, env=ortam, capture_output=True, text=True,
                           input=json.dumps({"tool_input": {"file_path": str(yazi)}}))
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        self.assertEqual(json.loads(r.stdout)["decision"], "block")
        r = subprocess.run(["bash", str(kok / "skills" / "kelime-terzisi" / "terzi.sh"), "kart"], cwd=proje, env=ortam,
                           capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        self.assertTrue(r.stdout.strip())
        self.assertFalse(iz.exists(), iz.read_text(encoding="utf-8") if iz.exists() else "")

    def test_kod_ve_ingilizce_dosyada_sessiz(self):
        p = Path(self.d.name) / "a.py"
        p.write_text(YZ, encoding="utf-8")
        self.assertEqual(self.calistir("yazim", {"tool_input": {"file_path": str(p)}}), "")
        q = Path(self.d.name) / "b.md"
        q.write_text("This is an English text. " * 40, encoding="utf-8")
        self.assertEqual(self.calistir("yazim", {"tool_input": {"file_path": str(q)}}), "")

    def test_bozuk_girdide_sessiz(self):
        import sys
        eski = sys.stdin
        sys.stdin = io.StringIO("{bozuk")
        try:
            self.assertEqual(kanca.main(["yazim"]), 0)
        finally:
            sys.stdin = eski

    def test_stop_kancasi_dongu_yapmaz(self):
        self.assertEqual(self.calistir("yanit", {"stop_hook_active": True, "transcript_path": "/yok"}), "")
