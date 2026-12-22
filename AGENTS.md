# Türkçe yazım (Kelime Terzisi)

Bu depoda ya da bu araçla Türkçe bir metin yazmadan önce türün insan örneklerini al ve çıktıdaki kurala uy:

```sh
python3 -m terzi yazim --tur TUR --konu "görevin kısa özeti"
```

Ajan, ansiklopedik, eposta, kurumsal ve rapor türlerinde yazdığın taslağı elle düzeltme. Teslimden önce düzelticiden geçir ve onun çıktısını teslim et. Düzeltme çoğunlukla 2 ile 3 dakika sürer ve Claude komut satırı aracını kullanır. Komutun süre sınırını en az 10 dakika yap ve bitmesini bekle:

```sh
python3 -m terzi duzelt TASLAK.md --tur TUR > METIN.md
```

Komut hata verirse (çıkış kodu 0 değilse) `METIN.md` boş kalır; onu teslim etme. Bu durumda, kullanıcı beklemek istemezse ve öbür türlerde taslağı denetle, yalnız bulunan yerleri düzelt ve taslağı teslim et:

```sh
python3 -m terzi denetle TASLAK.md --tur TUR
```

Teslimden önce son metni görevle karşılaştır. Yalnız eksilen, değişen ya da eklenen bilgiyi düzelt. Düzelticiden geçen metni taslakla da karşılaştır:

```sh
python3 -m terzi anlam TASLAK.md METIN.md
```

Ayrıntılı akış: `skills/kelime-terzisi/SKILL.md`.
