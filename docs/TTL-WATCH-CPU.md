# TTL izleyicisinin boşta CPU yükü — 3 Aralık 2026

`luci-app-ttl` 1.0.2-r3, her üç saniyede çalışan pahalı sorguları azaltır.
TTL değeri, etkinlik seçimi ve NSS/ECM politikası değiştirilmez.

- Ağ/ayar imzası ve nft tablo kontrolü: 3 saniye yerine 30 saniyede bir.
- Normal durumda her kısa turda ayrı `apply`/`guard` süreci açılmaz.
- ECM stop bayrağı ve hızlandırılmış akış sayacı hâlâ 3 saniyede bir kontrol
  edilir; dosyalar shell'in `read` komutuyla okunur. Bu hızlı yolda UCI,
  ubus, nft, cat veya alt shell çalıştırılmaz. Onarım yalnız gerekince çağrılır.
- Arayüz hotplug ve TTL ayarlarının reload olayları hemen uygulamaya devam eder.
  Firewall ayarı reload tetikleyicisi de eklenmiştir.
- TTL kapalıyken `load_settings` gereksiz ağ/ubus sorgularını çalıştırmaz.

## Cihaz ölçümü

Aynı cihazda eski/yeni izleyici için ayrı 30 saniyelik pencereler ölçüldü.
`/proc/PID/stat` içindeki kullanıcı/sistem ve beklenmiş alt süreç CPU süreleri
toplandı (14–17. alanlar).

| İzleyici | 30 saniyedeki toplam CPU tik artışı |
| --- | ---: |
| Eski | 159 |
| Yeni | 10 |

Bu kısa ölçümde izleyici ve alt süreçlerinin CPU süresi yaklaşık **%94 azaldı**.
Bu oran bütün sistemin CPU kullanımı veya VPN hız artışı değildir.
İki pencere eşzamanlı değildir; farklı iş yüklerinde sonuç değişebilir.

Cihazda güncelleme sonrası TTL açık, değer 64, nft tablosu etkin ve durum
hatası boş olarak doğrulandı. `/etc/config/mf297d-ttl` SHA256'sı değişmedi.
Önceki dosyalar cihazın `/tmp/mf297d-ttl-watch-fix-20261203` klasöründedir;
bu geçici yedek yeniden açılışta silinir.

Ölçülen cihazda durum sorgusu `ecm_present=false` döndürdü. Gerçek ECM
sıfırlaması bu ölçümde denenmedi; ilgili koruma yolları aşağıdaki taklit
kernel durumu testleriyle doğrulandı. Yeni bir paket APK'sı veya firmware
Release'i bu değişiklikle yayımlanmış değildir.

## Testler

Ubuntu'da `python3 tests/test_watch.py` ile beş test geçti:
normal durumda seyrek sorgulama, stop bayrağı sıfırlanınca bir sonraki kısa
turda onarım, yeni hızlandırılmış akış görülünce onarım, silinen nft tablosunun
yeniden uygulanması ve TTL kapalıyken nft sorgusu yapılmaması.
Cihazda backend ve init dosyaları `sh -n` kontrolünden geçti.

## Derlemeye alma

```sh
cd ~/MF297D
git pull --ff-only
sh nss/build.sh nand ~/build-mf297d-nand
```

Derleme betiği güncel `luci-app-ttl` kaynağını paket klasörüne taşır.
Mevcut TTL ayarları korunur; temiz kurulum varsayılanında TTL yine kapalıdır.
