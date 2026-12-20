"""Taslağın sonunda yazarın isteyene yazdığı notu metinden ayırır.

İnceleme 23.11.2026 (docs/v1.4-claude-taslak.md): sınav 3'te 50 Claude taslağının 9'u böyle bir notla bitiyordu ("Metin
yaklaşık 128 kelime", "Metne yıl eklemedim"), GPT taslaklarının hiçbiri; ürün notu iki metinde korudu ve hakem 3 ile 15
verdi (yalın 28). Not metnin parçası değildir: düzeltmeden önce ayrılır, değişmeden ayrıca verilir.
Kural sıkıdır (Codex incelemesi, 23.11.2026): blok metnin kendisinden ya da isteyenden açıkça söz etmeli. "Not: Başvurular
500 kelimeyi geçmemelidir", "Not: Faturayı da ekledim" ya da bir başlık çizgisinin altındaki bölüm metinde kalır.
Ayar (30.11.2026): etiketli 52 not ve 60 içerik bloğu; 1084 taslakta etiket dışı ayırma yok, 52 138 insan metninde ayırma yok (olcum/yazar_notu_tara.py).
İkinci ve üçüncü inceleme (Codex, 23.11.2026): "en az 500 kelime olmalı" gibi bir koşul kelime sayımı sayılmaz. Notun her
cümlesi yazarın yorumu olarak tanınmalıdır: metne ya da verilen bilgiye değinir, "Bugün 22 Kasım 2026" gibi yazarın tarihini
verir, ya da birinci ya da ikinci kişiyle konuşur ve yazma işine değinir ("ayrıntı eklemedim", "daha kısa bir metin
isterseniz"). "Kargo ücretsizdir.", "Faturayı da ekledim." ya da "Siparişi iade edebilirsiniz." gibi bir cümle varsa
blok metinde kalır. Kendi başına not olmayan bir cümle gövdede ve notun not cümlelerinde geçmeyen bir sayı, ay ya da gün
adı taşıyorsa ("Ürün 5 Aralık'ta kargoya verilecek") yine yeni bilgidir ve blok kalır.
"""
import re
import unicodedata
from datetime import date, timedelta

# Ayırıcı çizgi: önünde boş satır ya da metin başı olmalı (yoksa üstündeki satırın başlık çizgisidir).
_AYIRAC = re.compile(r"(?:\A|\n[ \t]*\n)[ \t]*(?:-{3,}|\*{3,}|_{3,})[ \t]*(?:\n|\Z)")
_NOT_BASI = re.compile(r"^[\s*_(\[]*not[\s*_]*:", re.I)
# Metnin kelime sayısı ("Metin yaklaşık 170 kelime", "Başlık hariç 253 kelime"); "Başvurular 500 kelimeyi geçmemeli" değil.
_SAYIM = r"\b(?:metin|metn\w*|başlık\w*|dahil|hariç|yaklaşık|tam)\W+(?:[\w’']+\W+){0,5}?\d+\s*(?:kelime|sözcük)"
# Yazarın kendi işi ("eklemedim", "kullandım", "belirtmedim") ve kaynağa ya da metne bir değinme birlikte.
_YAZDIM = (r"\b(?:ekle|kullan|bırak|yaz|tut|koy|hesapla|kur|genişlet|et|uydur|çıkar|yap|kısalt|uzat|seç|belirt|tekrarla)"
           r"(?:ma|me)?[dt][ıiuü]m\b|(?:yamadı|yemedi|amadı|emedi)(?:m|ğım|ğim)\b")
_DEGINME = (r"\bverdiğ(?:iniz|in)\b|\bvermediğ(?:iniz|in)\b|\bverilen (?:bilgi|öz|sayı)|\bverilmedi\w*|\bmetn\w*|\bmetin\w*|\buydur\w*"
            r"|\bdoğrula\w*|\bkelime")
# İsteyene yayın öncesi iş ("Yayımlamadan önce doğrulayın", "Metni güncel haber olarak yayımlayacaksanız").
_ISTEK = (r"\b(?:yayımla|yayınla)\w*\W+(?:[\w’']+\W+){0,10}?(?:doğrula|güncelle|kontrol|ekle|karşılaştır|düzelt|teyit)\w*"
          r"|\bmetn\w*\W+(?:[\w’']+\W+){0,6}?yayımla\w*"
          r"|köşeli parantez\w*\W+(?:[\w’']+\W+){0,14}?(?:doldur|doğrula|bırak)\w*"
          r"|\bisterse(?:niz|n)\b\W+(?:[\w’']+\W+){0,6}?(?:metn|metin|kısalt|uzat|tamamla)\w*")
_YAZDIM_RE, _DEGINME_RE = re.compile(_YAZDIM, re.I), re.compile(_DEGINME, re.I)
_SAYIM_RE, _ISTEK_RE = re.compile(_SAYIM, re.I), re.compile(_ISTEK, re.I)
# Kelime sayısı bir koşulsa ("en az 500 kelime olmalıdır", "300 kelimeyi geçmemeli") yazarın sayımı değildir.
_KOSUL_RE = re.compile(r"\ben (?:az|fazla|çok)\b|\b(?:asgari|azami|olmalı\w*|geçme\w*|aşma\w*|sınır\w*)", re.I)
_CUMLE = re.compile(r"(?<=[.!?…])[\s*_)\]]*\s+")
_AYLAR = ("ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık",
          "pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi", "pazar")
_SOMUT = re.compile(r"(?<!\d)\d+(?!\d)|\b(?:" + "|".join(_AYLAR) + r")\w*")
# Yazarın yorumu: isteyene sesleniş ("isterseniz", "değiştirebilirsin", "çıkarabilirsiniz") ya da yazarın bugünkü tarihi.
_SESLENIS_RE = re.compile(r"\bisterse(?:n|niz)\b|\w[rz](?:sın|sin|sun|sün)(?:ız|iz|uz|üz)?\b")
# Yazma işine değinme: isteyene seslenişte ayrıntı ya da istenen uzunluk ("ayrıntılı bilgi için arayın" değil); yazarın
# kendi işinde bunlara ek olarak eklemediği olgu ya da bilgi ("yeni bir olgu eklemedim").
_IS_SES = r"\bayrıntı(?!lı)\w*|\bdaha (?:kısa|uzun)\b|\b(?:kısalt|uzat|tamamla)\w*"
_IS_SES_RE, _IS_YAZ_RE = re.compile(_IS_SES), re.compile(_IS_SES + r"|\bolgu\w*|\bbilgi(?!lendir)\w*")
# Yazar bugünün tarihini verdiyse, metindeki tarihlerin geçtiğini ya da ileride olduğunu söyleyen cümle de yorumdur
# ("Bugün 22 Kasım 2026. Bu yılın 7 Ekim ve 4 Ekim tarihleri geçmiş durumda."); bugünün tarihi yoksa içerik sayılır.
_TARIH_YORUM_RE = re.compile(r"\btarih\w*\W+(?:[\w’']+\W+){0,4}?(?:geçmiş|geçti\w*|ileri)")
_BUGUN_RE = re.compile(r"\bbugün(?:ün tarihi)?\W+\d{1,2}\s+(?:" + "|".join(_AYLAR[:12]) + r")")


def _kucuk(metin):
    return unicodedata.normalize("NFC", metin).replace("I", "ı").replace("İ", "i").lower()


def _cumleler(blok):
    return [c for c in _CUMLE.split(_kucuk(blok)) if c.strip()]


def _sayim_mi(b):
    return any(_SAYIM_RE.search(c) and not _KOSUL_RE.search(c) for c in _cumleler(b))


def not_mu(blok):
    """Blok metne ya da isteyene değinen bir yazar notu mu?"""
    b = _kucuk(blok)
    return bool(_sayim_mi(b) or _ISTEK_RE.search(b) or (_YAZDIM_RE.search(b) and _DEGINME_RE.search(b)))


def _yorum_mu(c):
    """Cümle yazarın yorumu mu: metne, verilen bilgiye ya da yazarın işine değinir, isteyene seslenir ya da tarih verir."""
    if not_mu(c) or _DEGINME_RE.search(c) or _BUGUN_RE.search(c):
        return True
    return bool(_YAZDIM_RE.search(c) and _IS_YAZ_RE.search(c) or _SESLENIS_RE.search(c) and _IS_SES_RE.search(c))


def _somutlar(metin):
    """Sayılar ve ay ya da gün adları; ad en uzun eşleşen köke indirilir ("cumartesi" "cuma" sayılmaz)."""
    sonuc = set()
    for m in _SOMUT.finditer(metin):
        w = m.group(0)
        sonuc.add(w if w[0].isdigit() else max((a for a in _AYLAR if w.startswith(a)), key=len))
    return sonuc


def _yeni_bilgi(not_, govde):
    """Notta metinde kalması gereken bilgi var mı? Bir cümle yazarın yorumu değilse ya da kendi başına not olmayan bir
    cümle gövdede ve notun not cümlelerinde geçmeyen sayı, ay ya da gün adı taşıyorsa evet. (S071: "metni 190'a
    tamamlayayım" sayısı önceki not cümlesinde de geçer.)"""
    cumleler = _cumleler(not_)
    bugunlu = any(_BUGUN_RE.search(c) for c in cumleler)
    if not all(_yorum_mu(c) or bugunlu and _TARIH_YORUM_RE.search(c) for c in cumleler):
        return True
    bilinen = _somutlar("\n".join([_kucuk(govde), *(c for c in cumleler if not_mu(c))]))
    return any(_somutlar(c) - bilinen for c in cumleler if not not_mu(c) and not _BUGUN_RE.search(c))


def _paragraflar(metin):
    return [p for p in re.split(r"\n[ \t]*\n", metin) if p.strip()]


def _ayir_eski(metin):
    """23.11.2026 ayırıcısı, davranışı değişmeden ilk geçiş (eski çıktılarda ayrılan her not aynı ayrılır)."""
    duz = metin.replace("\r\n", "\n").replace("\r", "\n").rstrip()
    ayiraclar = list(_AYIRAC.finditer(duz))
    if ayiraclar:
        son = ayiraclar[-1]
        govde, not_ = duz[:son.start()].rstrip(), duz[son.end():].strip()
        par = _paragraflar(not_)
        if (govde.strip() and par and len(par) <= 3 and len(not_.split()) <= 120 and all(map(not_mu, par))
                and not _yeni_bilgi(not_, govde)):
            return govde, not_
    par = _paragraflar(duz)
    if len(par) > 1:
        not_ = par[-1].strip()
        govde = "\n\n".join(p.strip("\n") for p in par[:-1]).rstrip()
        if _NOT_BASI.match(not_) and len(not_.split()) <= 80 and not_mu(not_) and not _yeni_bilgi(not_, govde):
            return govde, not_
    return metin, ""


# Ek kurallar (Codex kod işi, 30.11.2026) yalnız eski ayırıcı bir not bulamadığında çalışır: ayıraçsız sarılı ya da
# sayımla başlayan son paragraf, boş satırsız çizgi altında "Not:", eski kuralın tanımadığı yorum cümleleri. Kuralların
# bir kısmı sınama kümesindeki sözlere yakındır; güvence kesinliktir: 1084 taslak, 52 138 insan metni, 9777 düzeltme
# çıktısında not olmayan blok ayrılmadı; ayardan gizli 9 notun 8'i ayrıldı.
# Boşluksuz çizgiden sonra açık bir not başı aranır. Çizgi, üstündeki satırın başlık alt çizgisi olabilir.
_EK_AYIRAC = re.compile(r"^[ \t]*(?:-{3,}|\*{3,}|_{3,})[ \t]*$", re.M)
_EK_NOT_BASI = re.compile(r"^[\s*_(\[]*(?:bir\s+)?not[\s*_]*:", re.I)
_KAPSAM = r"(?:[^\W\d_]+[ ,]+){1,7}(?:d[âa]hil|hariç|birlikte|sayılmadan|saymadan)"
_SAYIM_BASI = re.compile(rf"(?P<metin>metin,?\s+)?(?:{_KAPSAM}(?: ve {_KAPSAM})?\s+)?"
                         rf"(?:(?:yaklaşık|tam)\s+)?\d+\s+(?:kelime(?:dir)?|sözcük(?:tür)?)"
                         rf"(?:,\s+{_KAPSAM}|\s+\({_KAPSAM}\))?\.?")
_EK_SAYIM_RE = re.compile(_SAYIM + r"(?:dir|tür)?\b", re.I)
_VURGU = re.compile(r"\*([^*]+)\*|_([^_]+)_")
_PARANTEZ = re.compile(r"\(((?:[^()]|\([^()]*\))*)\)")
_KAYNAK_RE = re.compile(r"\b(?:verdiğ(?:iniz|in)|verilen|metindeki) (?:bilgi|öz|sayı|rakam|değer|veri)\w*")
_EDILGEN_RE = re.compile(r"\b(?:kullanıl|eklen|uydurul|yazıl)(?:ma|me)?d[ıi]\b")
_AKTARMA_RE = re.compile(r"\b(?:(?P<hedef>metne|rapora|duyuruya|yazıya) )?aktarıl(?:ma)?dı\b")
_METIN_RE = re.compile(r"\b(?:metin(?:de|den)?|metn(?:e|i|in|inde|inden))\b")
_EK_KOSUL_RE = re.compile(r"\ben (?:az|fazla|çok)\b|\b(?:asgari|azami|olmalı|geçme|aşma|sınır|içermeli|içermesi gerek|gerekir)")
# Madde ve fıkra numarasından sonraki nokta cümleyi bitirmez.
_EK_CUMLE = re.compile(r"(?<=[.!?…])(?!(?<=\d\.)[ \t]+(?:madde|fıkra|bent)[a-zçğıöşü]*\b)[*_)\]”\"’]*\s+|;|\n[ \t]*\n")
_EK_IS_YAZ_RE = re.compile(_IS_YAZ_RE.pattern + r"|\byeni (?:bir )?kural\w*|\b(?:başlık|imza|uzunluğ)\w*")
_EK_TARIH_YORUM_RE = re.compile(r"\btarih\w*\W+(?:[\w’']+\W+){0,4}?(?:geçmiş|geçti\w*|ileri|(?:yıl|ay|takvim)\w* aitse)")
_AY = "(?:" + "|".join(_AYLAR[:12]) + ")"
_GUN = "(?:" + "|".join(_AYLAR[12:]) + ")"
_TARIH = r"\d{1,2}\s+" + _AY
_BUGUN = r"bugün(?:ün tarihi)?,?\s+" + _TARIH + r"(?:\s+\d{4})?\b"
_EK_BUGUN_RE = re.compile(r"(?:ancak )?" + _BUGUN + r"(?:(?:\s+ve saat\s+\d{1,2}[:.]\d{2})?| olduğ(?:undan|u için)\b.*"
                       r"(?:\b(?:ileri|geçmiş)\b.*\bgörünüyor|\bmuhtemelen\b.*\bkastediyor))\.?")
_SISTEM_TARIHI_RE = re.compile(r"\bsistem (?:saati|tarihi)(?:ne göre)?\W+" + _TARIH + r"(?:\s+\d{4})?\b")
_TAKVIM_RE = re.compile(rf"(?P<tarih>{_TARIH})\b[^\d.!?;]+(?P<yil>\d{{4}})(?:['’]\w+)? denk gelirse {_GUN}"
                        rf" olur(?:, yani [^\d.!?;]+(?P<ek>{_TARIH}) {_GUN} olur)?[.*_)\]]*")

# Bu sözler ancak blokta ayrıca yazara ait bir not işareti varsa yorum sayılır.
_DUZENLEME_RE = re.compile(r"\b(?:iste(?:r|mez)se(?:n|niz)|\w+(?:sanız|seniz)|(?:fazla|gereksiz)ysa)\b.*"
                           r"\b(?:yeniden yaz|uyarla)(?:[aı]?rım|y?[ae]bilirim)\b"
                           r"|\b(?:iste(?:r|mez)se(?:n|niz)|fazlaysa) "
                           r"(?:(?:bunları|(?:(?:ilk|son) )?(?:başlığı|cümleyi|paragrafı|bölümü|fıkrayı)) )?çıkar(?:abilirim|ırım)\b"
                           r"|\b(?:söz|sözcük|ifade)\w* .*?\bdeğiştirmem yeterli\b"
                           r"|\b(?:paragraf|cümle|başlık|imza)\w* (?:güncelleye|düzelte|değiştire|ekleye)bilirsiniz\b"
                           r"|\bdosyaya eklememi isterseniz\b")
_KISI_NESNESI_RE = re.compile(r"\b(?:beni|seni|onu|bizi|sizi|onları|kişiyi|kişileri|üyeyi|üyeleri)\b.*\b(?:çıkar|uyarla|yeniden yaz)")
_YAYIN_ONCESI_RE = re.compile(r"\b(?:(?:yayımla|yayınla|paylaş|bas)madan|yayından|göndermeden) önce\b.*\b"
                              r"(?:(?:düzelt|doğrula|ekle|güncelle)(?:y?[ıi]n|m[ae]n[ıi]z[ıi]?|m[ae]y[ıi] unutmayın"
                              r"|m[ae]k isteyebilirsiniz)|(?:kontrol|teyit) (?:edin|etmenizi|etmek isteyebilirsiniz"
                              r"|edip\b.*\böneririm))\b")
_METIN_YORUMU_RE = re.compile(r"\bverilen (?:kural|hüküm)\w*\b.*\bcümleler(?:dir)?\b"
                              r"|\b(?:gerçek(?: geçmiş)? olaylar(?:dır)?|benim uydurmam|kurguladım|kurgusaldır)[.*_)\]]*$"
                              r"|\b(?:çapraz atıf|bağlayıcı ifade)\w*\b.*\bifadelerdir\b"
                              r"|\bayrıntı\w*\b.*\bgenel çerçeve\w* dayanıyor\b"
                              r"|\b(?:cümle|madde|fıkra|paragraf)\w*\b.*\baynı bilgileri (?:yeniden ifade ediyor|tekrarlıyor)\b"
                              r"|\b(?:bilgi|ayrıntı) eklememeye dikkat edin\b")
_HESAP_RE = re.compile(r"\bhesaplan(?:dı|mıştır)\b")
_FARK_RE = re.compile(r"\b(\d+) ile (\d+)(?:['’]\w+ farkından| arasındaki farktan)\b")
_SAYI = r"\d+(?:[,.]\d+)?"
_VERILEN_HESAP_RE = re.compile(rf"\b(?:değerleri|oranı|farkı) (?:verilen|metindeki) %?({_SAYI}) (?:ve|ile) "
                               rf"%?({_SAYI})(?:['’](?:dan|den|tan|ten))? hesaplan(?:dı|mıştır)[.*_)\]]*$")
_GONDERME_RE = re.compile(r"\bgöndermeden önce\b")
_GONDERILEN_RE = re.compile(r"\b(?:metni|e-postayı|mesajı|duyuruyu|raporu|yazıyı|\w+(?:sa|se))$")
_YAYIN_HEDEFI_RE = re.compile(r"\b(?:metn|metin|başlı[kğ]|paragraf|dipnot|alıntı|atıf|yazım)\w*")
# Ayrı tutulan bulguların sayısı gövdede geçmeyebilir.
_BOLUM_DISI_RE = re.compile(r"\b(?:bulgu|sonuç)\w* (?:ait )?olduğu için\b.*"
                            r"\bbölüm\w* (?:alınmadı|almadım|eklenmedi|eklemedim)[.*_)\]]*$")


def _ek_cumleler(blok):
    return [_kucuk(c.strip()) for c in _EK_CUMLE.split(unicodedata.normalize("NFC", blok)) if c.strip()]


def _sayimla_baslar(blok):
    """Son paragrafın ilk cümlesi kelime sayımı mı? Çıplak sayım için bütün paragraf sarılı olmalı."""
    vurgu = _VURGU.fullmatch(blok)
    b = (vurgu[1] or vurgu[2]).strip() if vurgu else blok
    parantez = _PARANTEZ.fullmatch(b)
    cumleler = _ek_cumleler(parantez[1] if parantez else b)
    sayim = _SAYIM_BASI.fullmatch(cumleler[0]) if cumleler else None
    return bool(sayim and not _EK_KOSUL_RE.search(cumleler[0]) and (vurgu or parantez or sayim["metin"]))


def _acik_not(c):
    aktarma = _AKTARMA_RE.search(c)
    return bool(_EK_SAYIM_RE.search(c) and not _EK_KOSUL_RE.search(c) or _ISTEK_RE.search(c)
                or _YAZDIM_RE.search(c) and _DEGINME_RE.search(c)
                or _EDILGEN_RE.search(c) and (_KAYNAK_RE.search(c) or _METIN_RE.search(c))
                or aktarma and aktarma["hedef"]
                or _YAYIN_ONCESI_RE.search(c) and _YAYIN_HEDEFI_RE.search(c))


def _bugun_mu(c):
    return bool(_EK_BUGUN_RE.fullmatch(_EK_NOT_BASI.sub("", c).strip("*_ )]")))


def _ek_yorum_mu(c, govde_somut):
    """Notun bağlamında cümle yazma işine ya da isteyene değiniyor mu?"""
    if _HESAP_RE.search(c):
        fark = _FARK_RE.search(c)
        return bool(_KAYNAK_RE.search(c) or fark and set(fark.groups()) <= govde_somut)
    return bool(_DEGINME_RE.search(c) or _YAZDIM_RE.search(c) and _EK_IS_YAZ_RE.search(c)
                or _SESLENIS_RE.search(c) and _IS_SES_RE.search(c)
                or _DUZENLEME_RE.search(c) or _METIN_YORUMU_RE.search(c))


def _takvim_gunu(m, govde_tarih, yeni_tarihler):
    ana, ek = (" ".join((m[k] or "").split()) for k in ("tarih", "ek"))
    if ana not in govde_tarih:
        return False
    if not ek or ek in govde_tarih:
        return True
    gun, ay = ana.split()
    try:
        tarih = date(int(m["yil"]), _AYLAR.index(ay) + 1, int(gun))
        komsular = [tarih + timedelta(days=fark) for fark in (-1, 1)]
    except (ValueError, OverflowError):
        return False
    yeni_tarihler.add(ek)
    return len(yeni_tarihler) == 1 and any(f"{t.day} {_AYLAR[t.month - 1]}" == ek for t in komsular)


def _ek_yeni_bilgi(not_, govde, sayim=False, genis=False):
    """Notun her cümlesi yoruma uymalı. Yorumun bağlama bağlı olduğu yerlerde yeni bilgi aranır.
    genis: üçüncü geçişin ek yorum cümleleri de tanınır (_uc_yorum_mu, _UC_BUGUN_RE)."""
    govde = _kucuk(govde)
    cumleler = [(c, sayim and i == 0 or _acik_not(c), _bugun_mu(c) or genis and _uc_bugun_mu(c))
                for i, c in enumerate(_ek_cumleler(not_))]
    bugunlu = any(bugun for _, _, bugun in cumleler)
    govde_somut = _somutlar(govde)
    govde_tarih = {" ".join(t.split()) for t in re.findall(rf"\b{_TARIH}\b", govde)}
    yeni_tarihler = set()
    bilinen = govde_somut | _somutlar("\n".join(c for c, kesin, _ in cumleler if kesin))
    for c, kesin, bugun in cumleler:
        gonderme = _GONDERME_RE.search(c)
        if gonderme:
            oncesi = _EK_NOT_BASI.sub("", c[:gonderme.start()]).strip("*_ ,")
            if oncesi and not _GONDERILEN_RE.search(oncesi) and not (genis and _YAZDIM_RE.search(oncesi)):
                return True
        yorum = _ek_yorum_mu(c, govde_somut) or genis and _uc_yorum_mu(c)
        aktarma = _AKTARMA_RE.search(c)
        if aktarma and not aktarma["hedef"]:
            return True
        hesap = _VERILEN_HESAP_RE.search(c)
        if hesap:
            # Kaynak değerler ondalık kesirleriyle birlikte gövdede bulunmalı. Hesabın sonucu nota ait.
            yeni = _somutlar(c[:hesap.start()]) - bilinen
            if not set(hesap.groups()) <= set(re.findall(_SAYI, govde)) or any(not s.isdecimal() for s in yeni):
                return True
            continue
        if _KISI_NESNESI_RE.search(c) or _HESAP_RE.search(c) and not yorum:
            return True
        if kesin or bugun or sayim and _BOLUM_DISI_RE.search(c):
            continue
        bas = _EK_NOT_BASI.match(c)
        takvim = _TAKVIM_RE.fullmatch(c[bas.end():].lstrip("*_ ")) if bas else None
        if takvim and _takvim_gunu(takvim, govde_tarih, yeni_tarihler):
            continue
        tarih = _SISTEM_TARIHI_RE.search(c)
        if takvim or not (yorum or _YAYIN_ONCESI_RE.search(c)
                          or (bugunlu or tarih and bas) and _EK_TARIH_YORUM_RE.search(c)):
            return True
        if tarih:
            c = c[:tarih.start()] + c[tarih.end():]
        if _somutlar(c) - bilinen:
            return True
    return False


def _ayir_ek(metin):
    duz = metin.replace("\r\n", "\n").replace("\r", "\n").rstrip()
    ayiraclar = list(_EK_AYIRAC.finditer(duz))
    if ayiraclar:
        son = ayiraclar[-1]
        govde, not_ = duz[:son.start()].rstrip(), duz[son.end():].strip()
        par = _paragraflar(not_)
        ust = duz[:max(0, son.start() - 1)].rsplit("\n", 1)[-1].strip()
        if (govde and not _EK_AYIRAC.fullmatch(govde) and 1 <= len(par) <= 3 and len(not_.split()) <= 120
                and (not ust or _EK_NOT_BASI.match(not_))):
            sayim = len(par) == 1 and _sayimla_baslar(not_)
            if (sayim or all(any(map(_acik_not, _ek_cumleler(p))) for p in par)) and not _ek_yeni_bilgi(not_, govde, sayim):
                return govde, not_
    par = _paragraflar(duz)
    if len(par) > 1:
        not_ = par[-1].strip()
        govde = duz[:duz.rfind(par[-1])].rstrip()
        if _EK_AYIRAC.fullmatch(govde) or len(not_.split()) > 80:
            return metin, ""
        sayim = not _EK_AYIRAC.fullmatch(govde.rsplit("\n", 1)[-1]) and _sayimla_baslar(not_)
        if (sayim or _EK_NOT_BASI.match(not_) and any(map(_acik_not, _ek_cumleler(not_)))) and not _ek_yeni_bilgi(not_, govde, sayim):
            return govde, not_
    return metin, ""


# Üçüncü geçiş (07.12.2026, sürüm 1.8 yama denemesi tanısı; docs/v1.8-yama-plani.md): sınav 7 ve 8'in kurumsal,
# ansiklopedik ve e-posta türlerindeki 58 taslakta 13 nottan 5'i kaçtı; ikisi ürün metninde kaldı (hakem 5 ve 10, yalın 29
# ve 34). Yalnız önceki iki geçiş not bulamadığında ve yalnız boş satırdan sonra gelen bir çizginin altındaki blokta
# çalışır. Blok bir not işaretiyle başlamalı ("Not:", "İki not:") ya da her paragrafında açık bir not cümlesi olmalı (kelime
# sayımı gibi). Tanınan ek yorumlar: yazarın imza, ad, yıl ya da tarih üstüne işi ("Yıl belirtmedim", "imzaya yalnızca unvan
# yazıldı"), yazarın bugünkü tarihinden metindeki tarihe yorum ("Bugün 6 Aralık 2026 olduğundan ... geçmişte kalıyor"),
# gönderememe ("Gönderme aracım olmadığı için e-posta gönderilmedi") ve yazarın işinden sonra "göndermeden önce".
_UC_NOT_BASI = re.compile(r"^[\s*_(\[]*(?:(?:bir|iki|üç|dört|birkaç|bazı)\s+)?not(?:lar)?[\s*_]*:", re.I)
# Ek yorumlar dar kalıplardır: "Not: Toplantı tarihini takvime ekledim" ya da "Not: İmzalı formu ekledim" metinde kalır.
_UC_YORUM_RE = re.compile(
    r"\byıl\w* (?:da |de )?(?:belirtmedim|eklemedim|yazmadım|belirtilmedi|eklenmedi|yazılmadı)\b"
    r"|\btarih\w* (?:[\w’']+ ){0,3}?(?:yazdım|bıraktım|dokunmadım)\b"
    r"|\b(?:imza\w*|ad(?:ı|ın|ını|ınız|ınızı)?|unvan\w*)\b.*\b(?:boş bıraktım|bıraktım|eklemedim|yazmadım|yazıldı|bırakıldı)\b"
    r"|\bgönderme (?:aracım|imkânım|imkanım|olanağım)\b")
_UC_BUGUN_RE = re.compile(r"\b(?:sistem (?:saati|tarihi)(?:ne göre)?,?\s+)?bugün(?:ün tarihi)?,?\s+" + _TARIH
                          + r"(?:\s+\d{4})?(?:,? yani| olduğundan| olduğu için)\b"
                          + r".*\b(?:geçmiş\w*|geçti\w*|ileri\w*|gelecek yıl\w*|denk gel\w*)")


def _uc_bugun_mu(c):
    return bool(_UC_BUGUN_RE.search(c))


def _uc_yorum_mu(c):
    return bool(_UC_YORUM_RE.search(c))


def _ayir_uc(metin):
    duz = metin.replace("\r\n", "\n").replace("\r", "\n").rstrip()
    ayiraclar = list(_AYIRAC.finditer(duz))
    if not ayiraclar:
        return metin, ""
    son = ayiraclar[-1]
    govde, not_ = duz[:son.start()].rstrip(), duz[son.end():].strip()
    par = _paragraflar(not_)
    if not govde.strip() or _EK_AYIRAC.fullmatch(govde) or not 1 <= len(par) <= 3 or len(not_.split()) > 120:
        return metin, ""
    sayim = len(par) == 1 and _sayimla_baslar(not_)
    # Not başı tek başına yetmez ("Not: İmzalı formu ekledim." metinde kalır): blokta ek kalıplardan biri de olmalı.
    ek = any(_uc_yorum_mu(c) or _uc_bugun_mu(c) for c in _ek_cumleler(not_))
    isaret = sayim or _UC_NOT_BASI.match(not_) and ek or all(any(map(_acik_not, _ek_cumleler(p))) for p in par)
    if isaret and not _ek_yeni_bilgi(not_, govde, sayim, genis=True):
        return govde, not_
    return metin, ""


def ayir(metin):
    """(gövde, not): taslağın sonundaki yazar notunu ayırır; not yoksa (metin, "")."""
    govde, not_ = _ayir_eski(metin)
    if not_:
        return govde, not_
    govde, not_ = _ayir_ek(metin)
    return (govde, not_) if not_ else _ayir_uc(metin)
