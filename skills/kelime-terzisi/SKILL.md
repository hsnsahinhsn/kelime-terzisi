---
name: kelime-terzisi
description: Türkçe metin yazmadan önce, yazdıktan sonra teslimden önce ya da yazılmış bir Türkçe metni düzeltirken kullan. Yazmadan önce türün insan yazısı örneklerini ve uydurma yasağını verir. Yazılmış metindeki yapay zekâ izlerini (tekdüze -mektedir sonları, şişirme sözler, çeviri kalıpları, şablon kapanış, uzun tire) denetçiyle bulur ve anlamı koruyarak düzeltir.
---

# Kelime Terzisi

Türkçe bir metin yazacaksan önce "Yazmadan önce", sonra "Yazdıktan sonra" bölümünü izle. Bitmiş bir metni düzelteceksen "Düzeltme akışı" bölümünü izle.

## Yazmadan önce

Metnin türünü seç ve şu komutu çalıştır. `--konu` için görevi tek cümleyle özetle.

```sh
bash <beceri klasörü>/terzi.sh yazim --tur TUR --konu "görevin kısa özeti"
```

Komut bu türde insanların yazdığı en çok altı kısa örnek ve bir kural verir. Örneklerden cümle kuruluşunu, ritmi ve kelime seçimini al; konularını ve sözlerini alma. Kurala uy: görevde olmayan tarih, son gün, süre, sayı, ad, koşul, onay, söz ya da kural ekleme.

Ölçümde bu adım 50 taslakta doğallığı ortalama 5,5 puan artırdı ve bilgi hatasını artırmadı. Kuralsız örneklerle yazan ajanlar ise bilgi uydurdu. Bu yüzden kuralı atlama.

E-posta, ajan, sosyal ve blog örnekleri bir kez indirilir (aşağıda `havuz`). Komut "insan örneği yok" derse (genel tür) metni örneksiz yaz.

## Yazdıktan sonra

Ajan, akademik, ansiklopedik, blog, eposta, kurumsal, rapor, sosyal ve teknik türlerinde yazdığın taslağı teslim etmeden önce düzelticiden geçir. Akademik, blog, sosyal ve teknik türlerinde bunun bir koşulu var: metni `yazim` komutunun verdiği örneklere bakarak yazmış ol. Bu dört türde örneksiz yazdığın taslağı düzelticiden geçirme, bölümün sonundaki gibi denetle.

1. Taslağı bir dosyaya yaz. Taslağı elle düzeltme; yazım kancası bulgu bildirirse de sonraki adıma geç.
2. Düzelticiyi çalıştır. Düzeltme çoğunlukla 1 ile 4 dakika sürer; ölçümde en uzunu yaklaşık 5 dakikaydı. Komut aracının süre sınırını en az 10 dakika yap (Claude Code'da `timeout: 600000`) ya da komutu arka planda çalıştırıp bitmesini bekle.

   ```sh
   bash <beceri klasörü>/terzi.sh duzelt TASLAK.md --tur TUR --yardimli > METIN.md
   ```

   `--yardimli`, taslağın `yazim` yardımıyla yazıldığını bildirir ve akademik, blog, sosyal ve teknik türlerinde uzun düzeltme yolunu açar. Öbür türlerde bir şey değiştirmez. Yardımsız yazılmış ya da kullanıcının verdiği bir metinde bu seçeneği kullanma.

3. Komutun çıkış koduna bak. 0 ise metin hazırdır. 3 ise `METIN.md` doludur, ama son anlam denetiminde açık kalan yerler vardır ve komut bunları standart hataya yazar. Yazılan her yeri taslakla karşılaştır; anlam gerçekten değiştiyse yalnız o yeri düzelt. Başka bir kod hatadır. 0 ve 3 kodlarında metni görevle ve taslakla karşılaştır. Eksilen, değişen ya da eklenen bilgi varsa yalnız o yeri en küçük değişiklikle düzelt. Üsluba dokunma ve metni yeniden yazma. En sık kaçan üç fark "Düzeltme akışı" bölümünün sonundadır.
4. `METIN.md` dosyasındaki metni teslim et. Görev bir uzunluk verdiyse ve metin belirgin biçimde kısa kaldıysa bunu kullanıcıya söyle; uzatmak için bilgi ekleme.

Claude komut satırı aracı yoksa, komut hata verirse ya da kullanıcı beklemek istemezse taslağı denetle, yalnız bulunan yerleri düzelt ve metnin düzelticiden geçmediğini söyle. Komut hata verince (çıkış kodu 0 ve 3 dışında) `METIN.md` boş kalır; boş dosyayı teslim etme.

Bu yol iki kilitli sınavda ölçüldü. Puanlar 100 üzerindendir; insan metinleri başka ölçümlerde 85 ile 97 puan aldı.

| Sınav | Yardımsız metin | Yalnız yazım yardımı | Yardım ve düzeltici | Ağır anlam hatası (düzeltilen / yardımsız) |
|---|---|---|---|---|
| Ajan, ansiklopedik, eposta, kurumsal, rapor (80 görev) | 29,9 | 31,0 | 52,2 | 12 / 30 |
| Akademik, blog, sosyal, teknik (64 görev) | 30,7 | 33,3 | 53,9 | 8 / 18 |

Düzelticiden geçen metinde, yalnız yazım yardımıyla yazılan metne göre daha çok ağır anlam hatası bulundu (ilk sınavda 23'e 19, ikincide 13'e 4). Bu yüzden 3. adımı atlama. Metinler istenen uzunluktan ortalama dörtte bir kısa kaldı. Raporda eşit uzunlukta kazanç görünmedi. Sınavlarda yalnız Claude modelleri yazdı, örnek havuzu da kuruluydu; bu puanlar başka modeller ve örneksiz yazım için geçerli değildir.

Haber, hukuk, anlati ve genel türlerinde metni bitirince denetle ve yalnız bulunan yerleri düzelt. Yazdığın metne bu türlerde düzelticiyi kendiliğinden çalıştırma: geliştirme ölçümlerinde anlatı, haber ve hukukta ağır anlam hatası yardımsız metinden fazla çıktı, genel türde ölçüm yok.

## Denetçi

Komut bu becerinin klasöründedir:

```sh
bash <beceri klasörü>/terzi.sh denetle METIN.md --tur TUR
bash <beceri klasörü>/terzi.sh denetle - --tur TUR < metin.txt
```

Türler: genel, ajan, rapor, blog, kurumsal, teknik, haber, ansiklopedik, akademik, hukuk, anlati, sosyal, eposta. `--json` makine için çıktı verir. Bulgular üç sınıftadır: yapay zekâ izi (puana girer), yazım (TDK) ve üslup (ayar). Güçlü bulgular önce gelir.

## Düzeltme akışı

Claude komut satırı aracı kuruluysa şu komutu çalıştır. Düzeltme birkaç dakika sürer; komut aracının süre sınırını en az 10 dakika yap.

```sh
bash <beceri klasörü>/terzi.sh duzelt METIN.md --tur TUR > DUZELTILMIS.md
```

Haber, akademik, blog, hukuk, teknik ve sosyal türlerinde komut, `--yardimli` verilmezse metni tek bir yalın düzeltme isteğiyle yeniden yazar. Yazım yardımı olmadan yazılmış taslaklarda tam akış bu türlerde yalın düzeltmeden tutarlı biçimde daha doğal çıkmadı. Ortalama doğallık farkı haberde 30 geliştirme görevinde yaklaşık -9 puandı; sınav 7'de akademikte -14,00, hukukta -0,85, teknikte -0,55, sosyalde -0,20 puandı. Blogda sonuçlar karışıktı: sınav 7'de +2,70, sınav 8'de -3,60 puan.

Bu tek istekli yolda anlam denetimi yapılmaz; komut bunu standart hataya yazar. Sonuç taslağın üçte birinden kısaysa komut hata verir. Öbür yolda çıkış kodu 3, "Yazdıktan sonra" bölümünün 3. adımındaki gibidir.

Taslak, isteyene yazılmış bir notla bitiyorsa (kelime sayısı ya da "tarih eklemedim" gibi) komut bu notu düzeltmeden önce ayırır. Not düzeltilmiş metne girmez, değişmeden standart hataya yazılır.

E-posta ve ajan türlerinde, `--yardimli` ile blog ve sosyal türlerinde de düzeltici indirilen insan örneklerine bakar. Komut "örnekleri indirin" uyarısı verirse bir kez `bash <beceri klasörü>/terzi.sh havuz` çalıştır (Vikipedi arşivlerinden, yaklaşık 2 dakika). `KT_GUNDELIK_HAVUZ` ayarlıysa o klasör kullanılır; klasör yoksa uyarı sürer.

Claude aracı yoksa v1.1 düzeltme istemini al ve metnin tamamını bu istemle yeniden yaz. Haber, akademik, blog, hukuk, teknik ve sosyal türlerinde komut yalın düzeltme istemini verir.

```sh
bash <beceri klasörü>/terzi.sh istem METIN.md --tur TUR --v11
```

Sonucu kaynakla karşılaştır. Şu komut değişen sayı, ad, olumsuzluk, alıntı, kod ve bağlantıları arar:

```sh
bash <beceri klasörü>/terzi.sh anlam METIN.md DUZELTILMIS.md
```

Uyarılarının çoğu yanlış alarmdır, bu yüzden her birine metinden bak. Komut neyi denetlemediğini de yazar; temiz sonuç anlamın aynı kaldığını göstermez. Sayıları, adları, tarihleri, alıntıları, koşulları ve ihtiyat sözlerini koru. Eksilen ya da değişen bilgiyi düzelt. Kaynakta olmayan bilgiyi çıkar.

Sonra en sık kaçan üç farka ayrıca bak (geliştirme ölçümünde kalan ağır anlam hatalarının çoğu bunlardı):
1. Kaynaktaki her istek, talimat ve söz aynı kaldı mı? Koşulsuz bir isteği koşula bağlama ("bildirin" yerine "gerekirse yazın" olmaz).
2. "Tamamı, yalnız, başlıca, çeşitli" gibi kapsam sözleri yerinde mi? Sayılmamış bir çokluğu sayıya çevirme.
3. Kaynakta olmayan küçük bir ayrıntı eklendi mi: iletişim yolu, biçim, olayların sırası, gerekçe? Varsa çıkar.

## Türe göre

- Haber: olayı ilk cümlede ver, -dı ile anlat; "belirtti, vurguladı, ifade etti" döngüsü kurma; alıntılar aynen kalır.
- Akademik ve hukuk: edilgen yapı ve -mektedir bu türlerde yerleşiktir; yalnız yığılmayı ve şişirmeyi düzelt.
- Blog ve sosyal medya: konuşur gibi yaz ama samimiyeti abartma; yazarın emoji alışkanlığını koru; soruyla ya da öğütle kapanma.
- E-posta: selam ve kapanış kalsın; "Umarım bu e-posta sizi iyi bulur" çeviri kalıbıdır.
- Ajan yanıtı: doğrudan cevapla başla; "Harika soru", "Elbette!", sondaki özet, "isterseniz şunu da yaparım" teklifi ve "Umarım yardımcı olur" yok. Bilgiyi etiketli kısa maddelere bölme; liste yalnız adımlar için.
- Teknik: komut, kod, sürüm ve arayüz adları değişmez.
