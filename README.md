# Kelime Terzisi

Kelime Terzisi, yapay zekâ ajanlarının yazdığı Türkçedeki yapay kalıpları bulur ve düzeltir. Bu kalıplara "AI slop" da denir: çeviri kokan cümleler, şişirilmiş anlatım, her cümleyi aynı ekle bitirmek, gereksiz uzun tire.

Araç iki işi yapar:

- Ajan Türkçe bir metin yazmadan önce türün insan yazısı örneklerini ve bir uydurma yasağını görür. Bir kanca yazılan metni denetler.
- Yazılmış bir metni denetler ve anlamını koruyarak yeniden yazar.

## Neler var

1. Denetçi: 98 kural, 13 tür. Bulgular üç sınıftadır: yapay zekâ izi, yazım (TDK) ve üslup.
2. Düzeltici: türe göre iki yoldan biriyle çalışır. Haber, akademik, blog, hukuk, teknik ve sosyal medya türlerinde metni tek bir yalın düzeltme isteğiyle yeniden yazar (Claude Opus). Ölçümde uzun akış bu türlerde yalın istemden tutarlı biçimde daha doğal çıkmadı. Öbür türlerde uzun akış çalışır: anlamı kilitli ilk yazım (rapor ve kurumsal dışında türün insan yazısı örnekleriyle), bilgi denetimi, bir okurun yapay bulduğu yerlerin yeniden yazımı, anlam onarımı, ikinci bir okur turu, en sonda üç turluk anlam döngüsü. Döngüde Opus anlam değişikliklerini arar ve yalnız ağır olanları en küçük değişiklikle onarır. Uzun akış Claude Sonnet ve Opus kullanır. Taslağın sonunda isteyene yazılmış bir not varsa ("Metin yaklaşık 128 kelime", "Not: Metne tarih eklemedim."), not düzeltmeden önce ayrılır ve ayrıca verilir.
3. Anlam kilidi: düzeltilmiş metinde değişen sayıyı, adı, olumsuzluğu, yönü, alıntıyı ve ihtiyat sözünü bulur.
4. Yazım istemi (`python3 -m terzi yazim`): türün en çok altı insan örneği ve bir uydurma yasağı. Claude Code becerisi (`skills/kelime-terzisi/`) ve `AGENTS.md` ajana bunu yazmadan önce çalıştırmasını söyler.
5. Yazım kancası (`hooks/`): ajanın yazdığı Türkçe dosyayı denetler.

## Ölçüm

Doğallık puanı, kör hakemin metni insan yazısı sayma olasılığıdır (0-100).

Düzeltici kilitli sınavlarla ölçülür: görevler ve geçme ölçütü sınavdan önce sabitlenir. Taslaklar üç yapay zekâ modeliyle yazılır (Claude Opus, Claude Sonnet ve GPT). Düzeltmeler kör bir GPT hakemiyle iki kez puanlanır. Anlam, iki kör GPT denetimiyle kaynak taslağa karşı denetlenir. Karşılaştırma yalın istemledir ("yapay zekâ izlerini gider").

Son sınav (sürüm 1.7, 12 türde 120 görev, her türde 10 görev):

Ölçütün üç koşulu vardı. Genel fark en az 5 puan, %95 aralığın alt ucu da 0'dan büyük olmalıydı. Hiçbir türün farkı -2 puanın altına düşmemeliydi. Ağır anlam hatası yalın istemdekinden fazla olmamalıydı. Üç koşul da tuttu.

- Genel fark 5,0 puandır (yüzde 11). %95 aralık 3,0 ile 7,2 puandır. Fark eşiğin hemen üstündedir, pay çok dardır.
- Yalın yol türlerinde düzeltici yalın istemin aynısını kullanır. Bu türlerin 60 görevi önceki sınavlardan alındı. Bunların 58'inde metin yalın istemle aynıdır, fark 0'dır. Sonunda yazar notu olan iki sosyal medya taslağında metinler ayrıştı ve bu iki görevin farkı toplam -10 puan oldu. Sosyal medyanın ortalaması bu yüzden -1,0 puandır.
- Uzun akış türlerinin 60 görevi bu sınav için yeni yazıldı. Bu görevlerde fark ortalama 10,2 puandır (yüzde 31, %95 aralık 6,7 ile 13,9). Düzeltici 60 görevin 48'inde daha yüksek, 10'unda daha düşük, 2'sinde eşit puan aldı.
- Uzun akış türlerinde kazanç: ajan yanıtı 18,1, anlatı 13,1, rapor 9,5, e-posta 7,3, ansiklopedik 6,9, kurumsal 6,3 puan. Her türde 10 görev vardır, bu yüzden tür sayıları tek başına güvenilir değildir.
- Hakem metinleri iki kez puanladı. Genel fark bir koşuda 6,0, öbür koşuda 4,0 puan çıktı.
- İki kör anlam denetiminin toplamında ağır anlam hatası düzelticide 21, yalın istemde 31 bulundu. Metni yalın istemle aynı olan 58 görev bu denetime girmedi.
- Uzun akış metin başına ortalama 5 dakika çalıştı (Claude, xhigh eforla). Yalın yol tek bir Claude çağrısıdır.

Önceki sınavlar:

- Sürüm 1.4.1 (75 yeni görev, her türde uzun akış): doğallık farkı 7,0 puandı (yüzde 22, %95 aralık 4,1 ile 9,8). Geçerli tek anlam denetiminde ağır anlam hatası düzelticide 17, yalın istemde 30 bulundu. Blog, hukuk, ansiklopedik ve haber türlerinde kazanç yaklaşık sıfırdı.
- Sürüm 1.3 (başka 75 görev): doğallık farkı 8,0 puandı (yüzde 28, %95 aralık 4,8 ile 11,4). Ağır anlam hatası 11'e 39 bulundu.
- Bu iki sınavın doğallık ölçütü en az yüzde 30 idi ve ikisinde de tutmadı. Anlam ölçütü 1.3 sınavında tuttu. 1.4.1 sınavında anlam denetimlerinden biri geçersizdi, bu yüzden resmî anlam sonucu çıkmadı.
- Bugünkü ölçütle yapılan iki sınavda genel fark 5,6 ve 7,4 puandı. İkisinde de bir tür -2 puanın altına düştü: önce akademik (-14,0), sonra blog (-3,6). Bu türler sonra yalın yola alındı.

Yazım istemi 50 taslakta, aynı görevin yalın istemle yazılmış taslağıyla karşılaştırıldı. İki kör yapay zekâ hakemi puanladı.

- Doğallık ortalama 5,5 puan arttı. 37 taslak iyileşti, 8 taslak kötüleşti.
- Kör bilgi denetiminde ağır hata sayısı artmadı (yalın istemde 7, yazım isteminde 6).
- Kural olmadan verilen örnekler bilgi uydurmayı artırdı (ağır hata 12). Kural bu yüzden istemin parçasıdır.
- Ölçümde haber ve akademik türlerinde altı örnek vardı. Bu depodaki serbest lisanslı örnekler bu iki türde daha azdır (haber 3, akademik 2).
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
python3 -m terzi yazim --tur TUR --konu "görevin kısa özeti"
python3 -m terzi denetle METIN.md --tur TUR
python3 -m terzi duzelt METIN.md --tur TUR > DUZELTILMIS.md
python3 -m terzi anlam METIN.md DUZELTILMIS.md
```

Türler: genel, ajan, rapor, blog, kurumsal, teknik, haber, ansiklopedik, akademik, hukuk, anlati, sosyal, eposta. `--json` makine için çıktı verir. `denetle` ve `duzelt` komutlarında dosya yerine `-` yazılırsa metin standart girdiden okunur.

## Gündelik örnekleri indir

`yazim` komutu e-posta, ajan yanıtı, sosyal medya ve blog türlerinde, düzeltici e-posta ve ajan yanıtı türlerinde insan yazısı örneklere bakar. Bu örnekler gerçek kişilerin Vikipedi tartışma mesajlarıdır, bu yüzden depoda yoktur. Eski bir ölçümde (87 taslak; e-posta, ajan yanıtı, sosyal medya ve blog) örneksiz çalışan düzelticinin ilk yazımı iki hakem ortalamasında 2,3 puan düşük çıktı.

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
