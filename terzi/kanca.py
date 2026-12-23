"""Claude Code kancaları: yazarken koruma.

- `yazim` (PostToolUse, Write/Edit/MultiEdit): ajan bir Türkçe metin dosyası yazınca denetler.
  Güçlü bulgu varsa en çok 3 tanesini ajana geri verir. Aynı dosya için bir kez düzeltme
  hakkı verir; ikinci yazımda susar. Write bütün dosyayı denetler; Edit ve MultiEdit yalnız
  yeni yazılan parçanın getirdiği izleri bildirir, belgede önceden duran cümleleri bildirmez.
- `yanit` (Stop, isteğe bağlı): ajanın son sohbet yanıtını denetler. Güçlü bulgu varsa bir kez
  düzeltme ister (stop_hook_active iken susar).

Kanca hiçbir durumda işi durdurmaz: hata, zaman aşımı ya da Türkçe olmayan metinde sessiz çıkar.
"""
import hashlib
import json
import os
import re
import sys
import tempfile
from difflib import SequenceMatcher
from itertools import accumulate
from pathlib import Path

UZANTI = {".md", ".markdown", ".txt", ".rst", ".html", ".tex"}
EN_COK = 3
# Kanca metnin türünü bilmez; taslağı düzelticiden geçecek türlerde ajan elle düzeltmeye geçmesin.
DUZELTICI_NOTU = (" Metin ajan, ansiklopedik, eposta, kurumsal ya da rapor türündeyse bu yerleri elle düzeltme: taslağı "
                  "`duzelt` komutundan geçir. `yazim` örneklerine bakarak yazdığın akademik, blog, sosyal ya da teknik "
                  "metinde de elle düzeltme: taslağı `duzelt --yardimli` komutundan geçir. Düzelticiden geçmiş metni olduğu "
                  "gibi bırak.")
# Küçük bir düzenlemede belgenin sahibi kullanıcı olabilir: bütün metni düzelticiye yollamak onun sözlerini de değiştirir.
PARCA_NOTU = (" Belgenin geri kalanına dokunma ve belgenin tamamını düzelticiden geçirme. Yalnız dosyanın tamamı senin "
              "yazdığın ve teslimden önce düzelticiden geçecek bir taslaksa bu yerleri elle düzeltme, düzelticiye bırak.")
PARCA = re.compile(r"\w+|\s+|[^\w\s]")
CUMLE_SONU = re.compile(r"[.!?…\n]")
TR_HARF = re.compile(r"[çğışöüÇĞİŞÖÜ]")
TR_SOZ = re.compile(r"\b(?:ve|bir|bu|için|ile|olarak|daha|gibi|değil|çok)\b", re.I)


def turkce_mi(metin):
    harf = sum(ch.isalpha() for ch in metin)
    if harf < 200:
        return False
    return len(TR_HARF.findall(metin)) / harf > 0.015 and len(TR_SOZ.findall(metin)) >= 5


def _durum_yolu(oturum):
    kok = Path(os.environ.get("XDG_STATE_HOME") or Path(tempfile.gettempdir())) / "kelime-terzisi-kanca"
    kok.mkdir(parents=True, exist_ok=True)
    ad = hashlib.sha256((oturum or "yok").encode()).hexdigest()[:16]
    return kok / f"{ad}.json"


def _durum(oturum):
    try:
        return json.loads(_durum_yolu(oturum).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _kaydet(oturum, d):
    try:
        _durum_yolu(oturum).write_text(json.dumps(d), encoding="utf-8")
    except OSError:
        pass


def guclu_izler(metin, tur):
    from .denetci import denetle
    return [b for b in denetle(metin, tur).yz if b.duzey == "guclu"]


def onceki_metin(girdi, metin, duzenleme):
    """Düzenlemeden önceki dosya: Claude Code'un verdiği eski hâl; yoksa düzenleme geri alınır. Yeni söz dosyada tam bir
    kez geçmiyorsa hangi yerin değiştiği bilinemez: None."""
    yanit = girdi.get("tool_response")
    if isinstance(yanit, dict) and isinstance(yanit.get("originalFile"), str):
        return yanit["originalFile"].replace("\r\n", "\n")
    for e in reversed(duzenleme):
        yeni = e.get("new_string") or ""
        if not yeni or metin.count(yeni) != 1:
            return None
        metin = metin.replace(yeni, e.get("old_string") or "")
    return metin


def _farklar(eski, yeni):
    """İki parça listesinin ayrıldığı yerler: (eskide bas, son, yenide bas, son), karakter konumuyla."""
    e, y = ([0, *accumulate(map(len, p))] for p in (eski, yeni))
    return [(e[i1], e[i2], y[j1], y[j2]) for op, i1, i2, j1, j2 in SequenceMatcher(None, eski, yeni).get_opcodes()
            if op != "equal"]


def degisen_yerler(eski, yeni):
    """Önce satırlar, sonra değişen satırların içinde sözcükler karşılaştırılır."""
    yerler = []
    for e1, e2, y1, y2 in _farklar(eski.splitlines(True), yeni.splitlines(True)):
        a, b = PARCA.findall(eski[e1:e2]), PARCA.findall(yeni[y1:y2])
        ic = _farklar(a, b) if len(a) * len(b) < 4_000_000 else [(0, e2 - e1, 0, y2 - y1)]  # süre sınırı
        yerler += [(e1 + a1, e1 + a2, y1 + b1, y1 + b2) for a1, a2, b1, b2 in ic]
    return yerler


def _cevre(metin, b):
    """İzin kendi cümlesindeki yakın çevresi: cümle ya da satır taşınınca değişmez."""
    once, sonra = metin[max(0, b.bas - 25):b.bas], metin[b.son:b.son + 25]
    return CUMLE_SONU.split(once)[-1].strip(), metin[b.bas:b.son], CUMLE_SONU.split(sonra)[0].strip()


def parca_izleri(eski, yeni, tur):
    """Düzenlemenin belgeye getirdiği güçlü izler. Değişmeyen yerdeki iz bildirilmez (bir düzenleme onu görünür kılsa
    bile); değişen yerdeki iz, eskiden silinen ya da değişen bir izle bire bir eşleşiyorsa yine bildirilmez."""
    izler = guclu_izler(yeni, tur)
    if not izler:
        return []
    yerler = degisen_yerler(eski, yeni)
    yeniler = [(b, {i for i, (_, _, y1, y2) in enumerate(yerler) if b.bas < y2 and b.son > y1}) for b in izler]
    yeniler = [(b, yer) for b, yer in yeniler if yer]
    eskiler = [(o, {i for i, (e1, e2, _, _) in enumerate(yerler) if o.bas < e2 and o.son > e1})
               for o in (guclu_izler(eski, tur) if yeniler else [])]
    eskiler = [(o, yer) for o, yer in eskiler if yer]
    # önce taşınan cümleler (çevresi aynı), sonra yerinde yeniden yazılanlar (aynı değişen yer)
    for ayni in (lambda b, _, o, __: _cevre(yeni, b) == _cevre(eski, o), lambda b, yer, o, eski_yer: yer & eski_yer):
        for x in list(yeniler):
            es = next((y for y in eskiler if y[0].kural == x[0].kural and ayni(*x, *y)), None)
            if es:
                eskiler.remove(es)
                yeniler.remove(x)
    return [b for b, _ in yeniler]


def bulgu_metni(guclu, kaynak, parca=False):
    guclu = guclu[:EN_COK]
    if not guclu:
        return ""
    satir = [f"Kelime Terzisi denetimi ({kaynak}): {'yeni yazdığın parçada' if parca else 'Türkçe metinde'} "
             f"{len(guclu)} güçlü yapay zekâ izi var."]
    for b in guclu:
        yer = "yeni parça" if parca else f"{b.cumle + 1}. cümle" if b.cumle >= 0 else "metnin geneli"
        alinti = f" «{b.alinti}»" if b.alinti else ""
        satir.append(f"- {yer}:{alinti} {b.mesaj}. Öneri: {b.oneri}")
    satir.append("Bu yerleri bir kez düzelt. Bilgiyi, sayıları ve anlamı koru; yeni bilgi ekleme. "
                 "Kullanıcının önceden yazdığı yerlere dokunma. Düzeltmeden sonra bu denetim tekrar istenmez.")
    return "\n".join(satir)


def yazim(girdi):
    arac = girdi.get("tool_input") or {}
    yol = arac.get("file_path") or arac.get("path")
    if not yol or Path(yol).suffix.lower() not in UZANTI:
        return None
    p = Path(yol)
    if not p.is_file() or p.stat().st_size > 400_000:
        return None
    metin = p.read_text(encoding="utf-8", errors="ignore")
    if not turkce_mi(metin):
        return None
    oturum = girdi.get("session_id", "")
    d = _durum(oturum)
    anahtar = str(p.resolve())
    if d.get(anahtar, 0) >= 1:
        return None  # bu dosya için düzeltme hakkı kullanıldı
    tur = os.environ.get("KELIME_TERZISI_TUR", "genel")
    duzenleme = arac.get("edits") or ([arac] if "new_string" in arac else [])  # MultiEdit, Edit; Write'ta boş
    if duzenleme:
        eski = onceki_metin(girdi, metin, duzenleme)
        izler = [] if eski is None else parca_izleri(eski, metin, tur)
    else:
        izler = guclu_izler(metin, tur)
    mesaj = bulgu_metni(izler, p.name, parca=bool(duzenleme))
    if not mesaj:
        return None
    d[anahtar] = d.get(anahtar, 0) + 1
    _kaydet(oturum, d)
    return {"decision": "block", "reason": mesaj + (PARCA_NOTU if duzenleme else DUZELTICI_NOTU)}


def son_yanit(transcript):
    """Konuşma kaydından son asistan metnini alır."""
    son = None
    try:
        satirlar = Path(transcript).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for s in reversed(satirlar):
        try:
            d = json.loads(s)
        except ValueError:
            continue
        if d.get("type") != "assistant":
            if d.get("type") == "user" and son is not None:
                break
            continue
        icerik = (d.get("message") or {}).get("content") or []
        parca = [c.get("text", "") for c in icerik if isinstance(c, dict) and c.get("type") == "text"]
        if parca:
            son = "\n".join(parca) + ("\n" + son if son else "")
    return son


def yanit(girdi):
    if girdi.get("stop_hook_active"):
        return None
    metin = son_yanit(girdi.get("transcript_path", ""))
    if not metin or not turkce_mi(metin) or len(metin.split()) < 60:
        return None
    mesaj = bulgu_metni(guclu_izler(metin, "ajan"), "son yanıt")
    if not mesaj:
        return None
    return {"decision": "block", "reason": mesaj + " Yanıtını düzeltilmiş hâliyle yeniden ver."}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    kip = argv[0] if argv else "yazim"
    try:
        girdi = json.loads(sys.stdin.read() or "{}")
        cikti = {"yazim": yazim, "yanit": yanit}[kip](girdi)
    except Exception:
        return 0  # kanca işi asla durdurmaz
    if cikti:
        print(json.dumps(cikti, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
