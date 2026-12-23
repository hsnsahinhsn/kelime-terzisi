# Türkçe yazım (Kelime Terzisi)

Bu depoda ya da bu araçla Türkçe bir metin yazmadan önce türün insan örneklerini al ve çıktıdaki kurala uy:

```sh
python3 -m terzi yazim --tur TUR --konu "görevin kısa özeti"
```

Ajan, akademik, ansiklopedik, blog, eposta, kurumsal, rapor, sosyal ve teknik türlerinde yazdığın taslağı elle düzeltme. Teslimden önce düzelticiden geçir ve onun çıktısını teslim et. Düzeltme çoğunlukla 1 ile 4 dakika sürer ve Claude komut satırı aracını kullanır. Komutun süre sınırını en az 10 dakika yap ve bitmesini bekle:

```sh
python3 -m terzi duzelt TASLAK.md --tur TUR --yardimli > METIN.md
```

`--yardimli`, taslağın `yazim` örnekleriyle yazıldığını bildirir. `yazim` örnek vermediyse akademik, blog, sosyal ve teknik türlerinde taslağı düzelticiden geçirme, aşağıdaki gibi denetle. Ajan, ansiklopedik, eposta, kurumsal ve rapor türlerinde örneksiz yazdığın taslağı da düzelticiden geçir; seçenek bu türlerde bir şey değiştirmez.

Çıkış kodu 3 ise metin yazılmıştır, ama son anlam denetiminde açık kalan yerler vardır. Komut bu yerleri standart hataya yazar; her birini taslakla karşılaştır ve anlam gerçekten değiştiyse yalnız o yeri düzelt.

Komut hata verirse (çıkış kodu 0 ve 3 dışında) `METIN.md` boş kalır; onu teslim etme. Bu durumda, kullanıcı beklemek istemezse ve öbür türlerde taslağı denetle, yalnız bulunan yerleri düzelt ve taslağı teslim et:

```sh
python3 -m terzi denetle TASLAK.md --tur TUR
```

Teslimden önce son metni görevle karşılaştır. Yalnız eksilen, değişen ya da eklenen bilgiyi düzelt. Düzelticiden geçen metni taslakla da karşılaştır:

```sh
python3 -m terzi anlam TASLAK.md METIN.md
```

Ayrıntılı akış: `skills/kelime-terzisi/SKILL.md`.
