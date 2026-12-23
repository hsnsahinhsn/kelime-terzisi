# Kelime Terzisi

Kelime Terzisi, yapay zekâ ajanlarının yazdığı Türkçedeki yapay kalıpları bulur ve düzeltir. Bu kalıplara "AI slop" da denir: çeviri kokan cümleler, şişirilmiş anlatım, her cümleyi aynı ekle bitirmek, gereksiz uzun tire.

Araç iki işi yapar:

- Ajan Türkçe bir metin yazmadan önce türün insan yazısı örneklerini ve bir uydurma yasağını görür. Dokuz türde (ajan yanıtı, akademik, ansiklopedik, blog, e-posta, kurumsal, rapor, sosyal medya, teknik) yazdığı taslak teslimden önce düzelticiden geçer. Bir kanca yazılan metni denetler.
- Yazılmış bir metni denetler ve anlamını koruyarak yeniden yazar.

## Neler var

1. Denetçi: 98 kural, 13 tür. Bulgular üç sınıftadır: yapay zekâ izi, yazım (TDK) ve üslup.
2. Düzeltici: türe göre iki yoldan biriyle çalışır. Haber, akademik, blog, hukuk, teknik ve sosyal medya türlerinde metni tek bir yalın düzeltme isteğiyle yeniden yazar (Claude Opus). Yazım yardımı olmadan yazılmış taslaklarda uzun akış bu türlerde yalın istemden tutarlı biçimde daha doğal çıkmadı. Taslak yazım yardımıyla yazıldıysa `--yardimli` seçeneği akademik, blog, sosyal medya ve teknik türlerinde de uzun akışı çalıştırır. Öbür türlerde her zaman uzun akış çalışır: anlamı kilitli ilk yazım (rapor ve kurumsal dışında türün insan yazısı örnekleriyle), bilgi denetimi, bir okurun yapay bulduğu yerlerin yeniden yazımı, anlam onarımı, ikinci bir okur turu, en sonda üç turluk anlam döngüsü. Döngüde Opus anlam değişikliklerini arar ve yalnız ağır olanları en küçük değişiklikle onarır. Açık kalan ağır bir bulgu varsa komut onu yazar ve 3 koduyla biter. Uzun akış Claude Sonnet ve Opus kullanır. Taslağın sonunda isteyene yazılmış bir not varsa ("Metin yaklaşık 128 kelime", "Not: Metne tarih eklemedim."), not düzeltmeden önce ayrılır ve ayrıca verilir. İmza, ad ya da yıl üstüne yazılmış notlar ("Yıl belirtmedim.") ve gönderememe notları da ayrılır.
3. Anlam kilidi: düzeltilmiş metinde değişen sayıyı, adı, olumsuzluğu, yönü, alıntıyı, ihtiyat sözünü, kodu ve bağlantıyı bulur. Kurallarla çalışır, uyarılarının çoğu yanlış alarmdır; neyi denetlemediğini de yazar.
4. Yazım istemi (`python3 -m terzi yazim`): türün en çok altı insan örneği ve bir uydurma yasağı. Claude Code becerisi (`skills/kelime-terzisi/`) ve `AGENTS.md` ajana bunu yazmadan önce çalıştırmasını söyler. Haber, hukuk, anlatı ve genel dışındaki türlerde komut, taslağın teslimden önce `duzelt` komutundan geçmesi gerektiğini de yazar. Akademik, blog, sosyal medya ve teknik türlerinde bunu yalnız örnek verdiyse yazar.
5. Yazım kancası (`hooks/`): ajanın yazdığı Türkçe dosyayı denetler. Var olan bir dosya düzenlenince yalnız yeni yazılan parçadaki izleri bildirir.

## Sürüm 2.2'de değişenler

- Yazma ve düzeltmeyi birleştiren akış akademik, blog, sosyal medya ve teknik türlerinde de çalışır. Sürüm 2.1'de bu akış ajan yanıtı, ansiklopedik, e-posta, kurumsal ve rapor türlerinde vardı. Ajan taslağı yazar, düzelticiden geçirir ve düzeltilmiş metni teslim eder. Bir düzeltme çoğunlukla 1 ile 4 dakika sürer. Sınav sonucu aşağıdadır.
- `duzelt` komutuna `--yardimli` seçeneği eklendi. Seçenek, taslağın `yazim` yardımıyla yazıldığını bildirir. Seçenek verilmezse komut önceki sürümdeki gibi çalışır.
- Haber, hukuk ve anlatı türlerinde akış değişmedi. Geliştirme ölçümlerinde bu yol bu türlerde yardımsız metinden fazla ağır anlam hatası verdi (10'ar görevde anlatı 21 ve 10, hukuk 8 ve 5, haber 5 ve 1).
- Düzeltme istemleri, yazım istemi ve modeller değişmedi.
- Uzun akışta son anlam denetiminden sonra açık kalan ağır bulgular artık bildirilir. Komut metni yazar, bulguları standart hataya ve `--json` çıktısında `acik_bulgular` alanına ekler ve 3 koduyla biter.
- Tek istekli yolda komut, anlam denetimi yapılmadığını yazar. Sonuç taslağın üçte birinden kısaysa hata verir.
- `anlam` komutu değişen kod parçalarını ve web adreslerini de bulur, cümle başındaki adları metnin başka yerlerindeki adlarla tanır ve neyi denetlemediğini yazar.
- Yazım kancası ve beceri betiği, bulunulan klasördeki aynı adlı Python dosyalarını yüklemez.
- Yazım kancası, var olan bir dosyada yapılan düzenlemeden sonra yalnız yeni parçayı denetler. Belgede önceden duran cümleler için uyarı vermez.

## Ölçüm

Doğallık puanı, kör hakemin metni insan yazısı sayma olasılığıdır (0-100).

Üç ayrı sınav vardır. Yaz ve düzelt sınavı iki adımın birlikte sonucunu ölçer. Yazım yardımı sınavı, ajanın yazmadan önce gördüğü örneklerin ve kuralın etkisini ölçer. Düzeltici sınavı, yazılmış bir metnin yeniden yazımını ölçer. Sınavların görevleri ve geçme eşikleri farklıdır, bu yüzden sayıları birbiriyle karşılaştırılmaz.

Kilitli sınavda görevler ve geçme ölçütü sınavdan önce sabitlenir. Ürün sınav süresince değişmez.

### Yaz ve düzelt (sürüm 2.2, akademik, blog, sosyal medya ve teknik, 64 yeni görev, her türde 16 görev)

| Metin | Doğallık puanı (0-100) |
|---|---|
| Yardımsız yapay zekâ metni | 30,7 |
| Yalnız yazım yardımıyla yazılan metin | 33,3 |
| Yazım yardımıyla yazılıp uzun akıştan geçen metin | 53,9 |
| İnsan metni (başka ölçümlerde) | 85 ile 97 |

Metinler insan düzeyine henüz ulaşmıyor.

Yazarlar, hakem, bilgi denetimi, örnek seçimi ve ölçüt sürüm 2.1 sınavındakiyle aynıdır (aşağıda). Akademik görevler DergiPark'taki makale özetlerinden (CC BY 4.0) çıkarıldı, öbür görevler GPT ile yazılmış kurgusal senaryolardır. Bu dört tür bir geliştirme ölçümünden sonra seçildi, sonuç yeni görevlerle sınandı. Ölçütün üç koşulu da tuttu.

- Yalnız yazım yardımına göre fark 20,6 puandır (%95 aralık 17,3 ile 24,2). İki hakem koşusunda 19,8 ve 21,5 puan çıktı.
- Türlere göre puan: sosyal medya 73,6, teknik 53,1, akademik 44,7, blog 44,3. Yalnız yazım yardımına göre fark: sosyal medya 31,8, teknik 20,1, blog 19,8, akademik 10,8 puan.
- Ağır anlam hatası düzeltilen metinlerde 8, yardımsız metinlerde 18 bulundu. Yalnız yazım yardımıyla yazılan metinlerle ayrı bir karşılaştırmada düzeltilen metinlerde 13, yazım yardımıyla yazılanlarda 4 ağır hata bulundu. Düzeltilen metin bu yüzden taslakla ve görevle karşılaştırılmalıdır.
- Metinler kısalır. Düzeltilen metinler istenen uzunluğun ortalama yüzde 76'sı kadardır. Bu oran yalnız yazım yardımında yüzde 92'dir. Uzunluk farkı hesapla çıkarılınca fark yaklaşık 17,4 puandır. Bu bir tahmindir ve geçme ölçütüne girmez.
- Bir düzeltme ortalama 147 saniye, en çok 298 saniye sürdü.

### Yaz ve düzelt (sürüm 2.1, 5 türde 80 yeni görev, her türde 16 görev)

| Metin | Doğallık puanı (0-100) |
|---|---|
| Yardımsız yapay zekâ metni | 29,9 |
| Yalnız yazım yardımıyla yazılan metin | 31,0 |
| Yazım yardımıyla yazılıp düzelticiden geçen metin | 52,2 |
| İnsan metni (başka ölçümlerde) | 85 ile 97 |

Metinler insan düzeyine henüz ulaşmıyor.

Taslakları Claude Opus 5.6 ve Claude Sonnet 5.6 yazdı. Her metni kör bir GPT hakemi iki kez puanladı. Bilgi, her karşılaştırmada iki kör GPT denetimiyle görev metnine karşı denetlendi. Örnekler görevin tam metnine göre seçildi ve örnek havuzu kuruluydu. Bütün görevler bilgi listesi içerir. Ansiklopedik görevler Vikipedi maddelerinden çıkarıldı, öbür görevler GPT ile yazılmış kurgusal iş senaryolarıdır.

Ölçütün üç koşulu vardı. Yalnız yazım yardımına göre fark en az 5 puan, %95 aralığın alt ucu 0'dan büyük olmalı ve iki hakem koşusunda da fark artı çıkmalıydı. Hiçbir tür gerilememeliydi. Ağır anlam hatası yardımsız metindekinden fazla olmamalıydı. Üç koşul da tuttu.

- Yalnız yazım yardımına göre fark 21,1 puandır (%95 aralık 17,7 ile 24,6). İki hakem koşusunda 21,5 ve 20,7 puan çıktı.
- Türlere göre fark: e-posta 34,8, ajan yanıtı 24,0, ansiklopedik 20,5, kurumsal 13,3, rapor 13,1 puan.
- Ağır anlam hatası düzeltilen metinlerde 12, yardımsız metinlerde 30 bulundu. Yalnız yazım yardımıyla yazılan metinlerle ayrı bir karşılaştırmada sayılar 23 ve 19 çıktı. Bu fark belirsizdir.
- Metinler kısalır. Düzeltilen metinler istenen uzunluğun ortalama dörtte üçü kadardır. Bu oran yalnız yazım yardımında yüzde 88'dir.
- Uzunluk farkı hesapla çıkarılınca fark yaklaşık 12,8 puandır (%95 aralık 7,9 ile 17,8). Bu bir tahmindir ve geçme ölçütüne girmez. Aynı hesapta rapor türünde kazanç görünmedi (0,6 puan).
- Bir düzeltme ortalama 142 saniye, en çok 247 saniye sürdü.
- Sınavda GPT yazmadı. Sonuç yalnız Claude modellerinin yazdığı metinler için geçerlidir. Örneksiz yazım bu sınavda ölçülmedi.

### Yazım yardımı (sürüm 1.9, 12 türde 120 yeni görev, her türde 10 görev)

Her görev iki kez yazıldı: bir kez yalnız görev metniyle, bir kez görev metni ve `yazim` çıktısıyla. Taslakları Claude Opus, Claude Sonnet ve GPT yazdı. E-posta, ajan yanıtı, sosyal medya ve blog türlerinde GPT yazmadı, çünkü bu türlerin örnekleri gerçek kişilerin mesajlarıdır. Her taslak kör bir hakemle iki kez puanlandı: Claude taslaklarını GPT, GPT taslaklarını Claude Opus puanladı. Bilgi, iki kör GPT denetimiyle görev metnine karşı denetlendi.

Haber, hukuk, akademik ve ansiklopedik görevleri gerçek kaynaklardan çıkarılan bilgi listeleridir: haber metinleri, Resmî Gazete yönetmelikleri, DergiPark özetleri ve Vikipedi maddeleri. Anlatı görevleri Sait Faik öykülerinin özetlerinden, blog görevleri kişisel blog yazılarından çıkarılan notlardan oluşur. Öbür türlerde görevler yazılmış iş senaryolarıdır. Ürünün örnek metinlerinin geldiği kaynaklar sınavın dışında tutuldu.

Ölçütün üç koşulu vardı. Genel fark en az 3 puan, %95 aralığın alt ucu da 0'dan büyük olmalıydı. Hiçbir türün farkı -2 puanın altına düşmemeliydi. Ağır bilgi hatası yardımsız taslaklardakinden fazla olmamalıydı. Üç koşul da tuttu.

- Genel fark 4,4 puandır (yüzde 13). %95 aralık 2,2 ile 6,6 puandır. 120 görevin 119'u tam puanlandı. Bir görevde iki hakem puanından biri alınamadı.
- Hakem metinleri iki kez puanladı. Genel fark bir koşuda 4,8, öbür koşuda 4,0 puan çıktı.
- En büyük kazanç: blog 15,1, e-posta 11,0, anlatı 7,4, sosyal medya 6,1 puan. En zayıf türler: akademik -1,6, haber 0,4, teknik 0,4, ansiklopedik 0,8 puan. Her türde 10 görev vardır, bu yüzden tür sayıları tek başına güvenilir değildir.
- Yazara göre fark: Claude Opus taslaklarında 6,5, Claude Sonnet taslaklarında 5,6, GPT taslaklarında -1,6 puan. Yardım GPT taslaklarını daha doğal yapmadı.
- İki kör bilgi denetiminin toplamında ağır bilgi hatası yardımlı taslaklarda 29, yardımsız taslaklarda 32 bulundu. Haber türünde yardımlı taslaklarda 6, yardımsız taslaklarda 1 ağır hata vardı.
- Örnek metinlerden 8 kelimelik bir diziyi aynen alan taslak 0 puan alacaktı. Böyle bir taslak çıkmadı.
- Yardımlı taslaklar ortalama 183, yardımsız taslaklar 186 kelimedir.

### Düzeltici (sürüm 1.7, 12 türde 120 görev, her türde 10 görev)

Taslaklar üç yapay zekâ modeliyle yazılır (Claude Opus, Claude Sonnet ve GPT). Düzeltmeler kör bir GPT hakemiyle iki kez puanlanır. Anlam, iki kör GPT denetimiyle kaynak taslağa karşı denetlenir. Karşılaştırma yalın istemledir ("yapay zekâ izlerini gider"). Düzeltici bu sınavdan sonra yalnız yazar notu ayırıcısında ve model sürümünde değişti (sınavda Claude 5.5, şimdi Claude 5.6 modelleri).

Ölçütün üç koşulu vardı. Genel fark en az 5 puan, %95 aralığın alt ucu da 0'dan büyük olmalıydı. Hiçbir türün farkı -2 puanın altına düşmemeliydi. Ağır anlam hatası yalın istemdekinden fazla olmamalıydı. Üç koşul da tuttu.

- Genel fark 5,0 puandır (yüzde 11). %95 aralık 3,0 ile 7,2 puandır. Fark eşiğin hemen üstündedir, pay çok dardır.
- Yalın yol türlerinde düzeltici yalın istemin aynısını kullanır. Bu türlerin 60 görevi önceki sınavlardan alındı. Bunların 58'inde metin yalın istemle aynıdır, fark 0'dır. Sonunda yazar notu olan iki sosyal medya taslağında metinler ayrıştı ve bu iki görevin farkı toplam -10 puan oldu. Sosyal medyanın ortalaması bu yüzden -1,0 puandır.
- Uzun akış türlerinin 60 görevi bu sınav için yeni yazıldı. Bu görevlerde fark ortalama 10,2 puandır (yüzde 31, %95 aralık 6,7 ile 13,9). Düzeltici 60 görevin 48'inde daha yüksek, 10'unda daha düşük, 2'sinde eşit puan aldı.
- Uzun akış türlerinde kazanç: ajan yanıtı 18,1, anlatı 13,1, rapor 9,5, e-posta 7,3, ansiklopedik 6,9, kurumsal 6,3 puan. Her türde 10 görev vardır, bu yüzden tür sayıları tek başına güvenilir değildir.
- Hakem metinleri iki kez puanladı. Genel fark bir koşuda 6,0, öbür koşuda 4,0 puan çıktı.
- İki kör anlam denetiminin toplamında ağır anlam hatası düzelticide 21, yalın istemde 31 bulundu. Metni yalın istemle aynı olan 58 görev bu denetime girmedi.
- Uzun akış metin başına ortalama 5 dakika çalıştı (Claude, xhigh eforla). Yalın yol tek bir Claude çağrısıdır.

Düzelticinin önceki sınavları:

- Sürüm 1.4.1 (75 yeni görev, her türde uzun akış): doğallık farkı 7,0 puandı (yüzde 22, %95 aralık 4,1 ile 9,8). Geçerli tek anlam denetiminde ağır anlam hatası düzelticide 17, yalın istemde 30 bulundu. Blog, hukuk, ansiklopedik ve haber türlerinde kazanç yaklaşık sıfırdı.
- Sürüm 1.3 (başka 75 görev): doğallık farkı 8,0 puandı (yüzde 28, %95 aralık 4,8 ile 11,4). Ağır anlam hatası 11'e 39 bulundu.
- Bu iki sınavın doğallık ölçütü en az yüzde 30 idi ve ikisinde de tutmadı. Anlam ölçütü 1.3 sınavında tuttu. 1.4.1 sınavında anlam denetimlerinden biri geçersizdi, bu yüzden resmî anlam sonucu çıkmadı.
- Sürüm 1.7 ölçütüyle yapılan önceki iki sınavda genel fark 5,6 ve 7,4 puandı. İkisinde de bir tür -2 puanın altına düştü: önce akademik (-14,0), sonra blog (-3,6). Bu türler sonra yalın yola alındı.

### Önceki ölçümler (kilitsiz)

Yazım istemi sürüm 1.3'te 50 taslakta, aynı görevin yalın istemle yazılmış taslağıyla karşılaştırıldı. İki kör yapay zekâ hakemi puanladı.

- Doğallık ortalama 5,5 puan arttı. 37 taslak iyileşti, 8 taslak kötüleşti.
- Kör bilgi denetiminde ağır hata sayısı artmadı (yalın istemde 7, yazım isteminde 6).
- Kural olmadan verilen örnekler bilgi uydurmayı artırdı (ağır hata 12). Kural bu yüzden istemin parçasıdır.
- Rapor ve kurumsal türlerinin örnekleri (Wikimedia Türkiye topluluğunun duyuruları ve toplantı notları, CC BY-SA) yalnız `yazim` komutunda kullanılır. Ölçümde (48 taslak) yazarken doğallığı değiştirmediler ama hafif bilgi hatasını 8'den 2'ye indirdiler; düzelticinin ilk yazımında doğallığı biraz düşürdüler (-1,2, anlamlı değil), bu yüzden düzeltici bu iki türde örneksiz yazar.
- İlk yazımda anlam kilidi: kör denetimde anlam kayması bulguları 53'ten 26'ya indi, doğallık düşmedi (45 taslak).

## Kurulum

Python 3.11 ya da üstü gerekir (3.11 ve 3.14 ile sınandı). Ek paket gerekmez. Düzeltici için Claude Code komut satırı aracı (`claude`) kurulu ve oturum açık olmalıdır. Denetçi ve anlam kilidi ağsız çalışır.

```sh
git clone https://github.com/hsnsahinhsn/kelime-terzisi.git
cd kelime-terzisi
python3 -m terzi --surum
```

Claude Code eklentisi olarak denemek için deponun üst klasöründe `claude --plugin-dir ./kelime-terzisi` çalıştırın.

## Kullanım

```sh
# Yazılmış bir metni denetle ve düzelt
python3 -m terzi denetle METIN.md --tur TUR
python3 -m terzi duzelt METIN.md --tur TUR > DUZELTILMIS.md
python3 -m terzi anlam METIN.md DUZELTILMIS.md

# Yazım yardımıyla yaz, sonra düzelt
python3 -m terzi yazim --tur TUR --konu "görevin kısa özeti"
python3 -m terzi duzelt TASLAK.md --tur TUR --yardimli > METIN.md
python3 -m terzi anlam TASLAK.md METIN.md
```

Türler: genel, ajan, rapor, blog, kurumsal, teknik, haber, ansiklopedik, akademik, hukuk, anlati, sosyal, eposta. Haber, hukuk, anlati ve genel dışındaki türlerde `yazim` yardımıyla yazılan taslağı `duzelt --yardimli` ile düzeltin. Düzeltilen metni görevle ve taslakla karşılaştırıp teslim edin. `duzelt` komutunun çıkış kodu 0 ise metin hazırdır. Kod 3 ise metin yazılmıştır, ama anlamı değişmiş olabilecek yerler standart hataya yazılmıştır; bu yerleri elle denetleyin. Başka bir kod hatadır ve metin yazılmaz. Yardımsız yazılmış metinde bu seçeneği kullanmayın. Komut birkaç dakika sürer. Bir ajan çalıştırıyorsa komutun süre sınırı en az 10 dakika olmalıdır. `--json` makine için çıktı verir. `denetle` ve `duzelt` komutlarında dosya yerine `-` yazılırsa metin standart girdiden okunur.

## Gündelik örnekleri indir

`yazim` komutu e-posta, ajan yanıtı, sosyal medya ve blog türlerinde insan yazısı örneklere bakar. Düzeltici e-posta ve ajan yanıtı türlerinde, `--yardimli` ile sosyal medya ve blog türlerinde de bu örnekleri kullanır. Bu örnekler gerçek kişilerin Vikipedi tartışma mesajlarıdır, bu yüzden depoda yoktur. Eski bir ölçümde (87 taslak; e-posta, ajan yanıtı, sosyal medya ve blog) örneksiz çalışan düzelticinin ilk yazımı iki hakem ortalamasında 2,3 puan düşük çıktı.

`python3 -m terzi havuz` komutu bu örnekleri Türkçe Vikipedi'nin tartışma arşivlerinden (2005-2021) çıkarır. Bir kez çalıştırmak yeter, yaklaşık 2 dakika sürer. Sayfalar 19.11.2026 tarihli sürümlerine sabitlenir.

Dosyalar `~/.cache/kelime-terzisi` içine yazılır. `XDG_CACHE_HOME` ayarlıysa komut onun altındaki `kelime-terzisi` klasörünü kullanır. Başka bir klasör için `--kok DIR` verin ve `KT_GUNDELIK_HAVUZ` değerini `DIR/havuz` yapın.

Metinler CC BY-SA 4.0 lisanslıdır. Yazarlar sayfa geçmişlerinde yer alır. Dosyaları bir Git deposuna eklemeyin. `duzelt`, seçtiği birkaç kısa örneği Claude'a giden isteme koyar.

## Testler

```sh
python3 -m unittest discover -s tests -t . -q
```

Testler ağ ve veri olmadan çalışır.

## Lisans

Kod MIT lisanslıdır (`LICENSE`). Başka projelerden uyarlanan kurallar ve kendi lisansıyla gelen örnek metinler `UCUNCU-TARAF.md` dosyasında listelenir.
