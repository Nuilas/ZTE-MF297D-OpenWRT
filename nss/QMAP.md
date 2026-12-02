# MF297D LTE QMAP veri yolu

Bu entegrasyon kullanıcının `qmap-apply.sh` ve beraberindeki
`qmi.sh-qmap.patch` / `qmi.sh.qmap` dosyalarını temel alır.
Watchdog değiştirilmez. Cihaza kendiliğinden komut göndermez.

QMI modem yönetimi korunur: protokol yine `qmi`, kontrol cihazı yine
`/dev/cdc-wdm0` olur. `uqmi`, `luci-proto-qmi` ve `qmi_wwan` kaldırılmaz.
Değişen, USB üzerinden LTE verisinin QMAP paketleri halinde taşınmasıdır.
Çekirdek bu paketleri `qmimux` arayüzünde ayırır; netifd LTE adreslerini,
rotalarını ve DNS bilgisini bu arayüze bağlar. IPv4 ve IPv6 WDS oturumları
aynı mux kimliğine ayrı ayrı bağlanır.

Yeni derleme için eklenen varsayılanlar:

```uci
config interface 'lte'
 option proto 'qmi'
 option device '/dev/cdc-wdm0'
 option qmap '1'
 option mux_id '1'
 option dl_max_size '16384'
 option dl_max_count '32'
```

Bu parça mevcut LTE bölümünün tamamının yerine kopyalanmamalıdır.
APN, PIN, açılışta başlatma, güvenlik duvarı ve diğer kullanıcı ayarları korunur.
Genel imajdaki `auto '0'` tercihi değiştirilmez. UCI defaults yalnız eksik QMAP
seçeneklerini ekler; açıkça kaydedilmiş `qmap '0'` değerini değiştirmez.

## Ubuntu'da derleme

```sh
cd ~/MF297D
git pull --ff-only
sh nss/build.sh nand ~/build-mf297d-nand
```

Hem `configure.sh` hem `build.sh` uqmi kaynak yamasını uygular. Varsa
`files/lib/netifd/proto/qmi.sh` kopyası da kontrol edilir; eski bir yedek,
paketteki yeni dosyayı ezemez. Kaynak beklenen sürümle uyuşmuyorsa derleme
dosyaları değiştirmeden durur. Aynı entegrasyon tekrar uygulanabilir.
Uygun kaynak kontrolü, modem/bootloader hash kontrolü değildir.

Yama modemden QMAP kabulünü kontrol eder; reddedilirse düz IP oturumu
başlatmış gibi devam etmez. USB alım tamponu için alt arayüz MTU'su
16385, normal `qmimux` IP MTU'su varsayılan olarak 1500 olur. Büyük alt
arayüz MTU'su internet paketlerinin 16 KB gönderildiği anlamına gelmez.
Bu entegrasyon tek LTE mux kullanımını temel alır; başka yazılımların aynı
modemde oluşturduğu çoklu mux düzeniyle birlikte doğrulanmamıştır.

## Kurulumdan sonra elle doğrulama

Bu komutlar yalnız bilgi okur:

```sh
uci show network.lte
ifstatus lte
ip -d link show wwan0
ip -d link show "$(ifstatus lte | jsonfilter -e '@.l3_device')"
uqmi -s -d /dev/cdc-wdm0 -t 2000 --wda-get-data-format
logread | grep -E 'QMAP|qmimux|netifd.*lte'
```

LTE açıkken `ifstatus lte` içindeki `l3_device` alanında `qmimux…`, modem
formatında ham IP ve QMAP beklenir. QMAP, NSS hızlandırmasının veya belirli
bir indirme hızının garantisi değildir. TTL/NSS politikaları değiştirilmez.

## Geri dönüş

QMAP veri biçimi modem üzerinde kalabildiği için yalnız `ifup` yeterli değildir.
Normal QMI ham IP yoluna dönmek için, bağlantının kesilmesini bekleyerek:

```sh
uci set network.lte.qmap='0'
uci commit network
sync
reboot
```

Verilen scriptteki `divine-talaria restart`, internet erişimi kontrolü ve
otomatik rollback/reboot firmware açılışına eklenmemiştir. Watchdog'a hiçbir
yama uygulanmaz. Scriptte belirtilen QMI reset komutu da kullanılmaz.

## Doğrulama kapsamı

```sh
python3 nss/tests/test_qmap.py
```

Kaynak uygulama/tekrar uygulama, kullanıcı ayarlarının korunması, eski overlay
kontrolü ve taklit modem ile QMAP hata yolları çevrimdışı test edilir.
Bu kaynak güncellemesi yeni firmware Release'i değildir. Yeni imajın gerçek
SIM, yeniden açılış ve hız testleri ayrıca yapılmalıdır.
