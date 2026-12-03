# ZTE MF297D — OpenWrt + NSS ve LuCI güncelleme

Çekirdekle uyumsuz eski Wi-Fi/NSS modüllerinin firmware'e girmesini engelleyen
[modül ABI kontrolü](docs/MODULE-ABI-CHECK.md) eklendi.

TTL izleyicisinin boşta yaptığı ağır sorgular azaltıldı; arayüz olayları ve
kısa ECM koruma kontrolü korunuyor. [Değişiklik ve cihaz CPU ölçümü](docs/TTL-WATCH-CPU.md).

## LTE QMAP kaynak entegrasyonu

LTE veri yolu için QMAP/qmimux desteği derlemeye eklendi. QMI modem yönetimi
korunur; watchdog değiştirilmez. Ubuntu derleme komutu, ayarlar ve geri dönüş:
[QMAP kurulumu ve doğrulama](nss/QMAP.md). Mevcut Release imajları bu kaynak
değişikliğiyle yeniden derlenmiş değildir.

## Xray/VPN performans düzeltmeleri (kaynak güncellemesi)

Sorumluluk reddi. Cihazın bilinen bir brick kurtarma yöntemi yok. Uart erişimi bulamadık. Cihazınızı brick ederseniz çöp etmiş olursunuz. Sorumluluk tamamen size aittir.

MF297D NSS için IPv4 TX checksum, NSS sahibiyle uyumlu TSO kontrolü ve WAN
GRO/GSO durum düzeltmesi eklendi. Özgün Xray ile önceki ölçümler:

- TTL 64 açık HTTPS/Vision internet VPN testleri: **345–438 Mbps**; düz TCP Speedtest sonucu değildir.
- Geçici CPU1 yerleşimiyle en yüksek: **473 Mbps**; sürekli hız garantisi değildir.
- Yaklaşık **202 Mbps** sabit VPN trafiğinde ortalama **%52 CPU**.
- Ayrı yerel TLS/VLESS Vision testi: **574 Mbps**; internet hızı değildir.

Canlı test LAN1 ve IPv4 üzerinde yapıldı. Servis yeniden başlatma, otomatik
tekrar uygulama, yanlış çekirdek kimliğini reddetme ve geri alma doğrulandı.
Yeniden açılış sonuçları ve test kapsamı
[VPN/TTL doğrulama belgesinde](docs/VPN-TTL-VALIDATION.md).
Normal derleme özgün Xray kullanır; CPU sabitleme uygulanmaz.

**Düz TCP Speedtest için 500 Mbps sorunu çözülmüş değildir.** 29 Kasım'da aynı
sunucuyla, TTL 64 açık yapılan tekrarlı testlerde özgün Xray **79–88 Mbps**,
TLS okuma/yazma blok birleştirme yaması **121–129 Mbps** verdi. Bunlar
speedtest-go sonuçlarıdır. Kullanıcının sonraki Windows Ookla testi **193,19 Mbps
indirme / 50 Mbps yükleme** verdi; önceki sonuç **126 / 56 Mbps** idi. Farklı
zamanlardaki bu kullanıcı ölçümü, kontrollü eşzamanlı karşılaştırma değildir.
[İsteğe bağlı deneysel Xray yaması ve Ubuntu derleme komutları](nss/experiments/xray-tls-batch/README.md)
ayrıdır; normal derlemeye kendiliğinden eklenmez. Yerel HTTPS hızını genel VPN
hızı olarak değerlendirmeyin.

**TTL sabitleme varsayılan olarak kapalıdır.** LuCI'de Network → TTL Control
sayfasından isteğe bağlı açılır; hazır IPv4 değeri 64'tür. TSO/GRO performans
düzeltmeleri TTL kapalıyken de etkindir. Mevcut derleme ayarların korunur.

**Bu düzeltmeler kaynak kodundadır. Önceden yayımlanan Release imajları bunları
içermez; kaynakları güncelleyip firmware'i yeniden derlemelisin.** Çekirdek modülü
her imajın kendi çekirdeğiyle derlenir; başka imajdan `.ko` kopyalama.
Mevcut derleme alanında örnek:

```sh
cd ~/MF297D
git pull --ff-only
sh nss/build.sh nand ~/build-mf297d-nand
```

[Teknik açıklama, testler ve devre dışı bırakma](nss/HOST-TX-TUNING.md).


## OpenWrt zaten kuruluysa: arayüzden güncelle

**LuCI sysupgrade desteği eklendi ve gerçek NAND yükseltmesiyle test edildi.**
`fit-v1` açılış desteği etkin cihazda:

1. [Güncel Release'ten](https://github.com/ozgunokan/ZTE-MF297D-OpenWRT/releases/latest) **`openwrt-mf297d-nss-sysupgrade.bin`** indir.
2. **<http://192.168.1.1> → System → Backup / Flash Firmware** bölümünü aç.
3. **Flash new firmware image** ile dosyayı seç. Ayarların kalsın istiyorsan **Keep settings** açık olsun.
4. Doğrulama sonrası **Continue** ile yükle; birkaç dakika güç ve Ethernet bağlantısını kesme.

**RESET kurtarması, radyo firmware'leri, ART/MAC ve bootloader korunur.** Normal
sysupgrade ENV'ye de yazmaz. Eski `...-nand.bin` bu dosyayla aynı biçimde değildir;
arayüzde yalnız **`...-sysupgrade.bin`** kullanılır.

[Basit güncelleme ve kendi firmware'ini derleme](docs/SYSUPGRADE.md) ·
[Eski kurulumda tek seferlik etkinleştirme](docs/SYSUPGRADE-BOOTSTRAP.md)

## Stok MF297D B18: ilk kurulum

**Tek paket: [MF297D-Ilk-Kurulum.zip](https://github.com/ozgunokan/ZTE-MF297D-OpenWRT/releases/tag/mf297d-2026.11.28-install-kit).**
ZIP içinde yönetici 1.0.7, düzeltilmiş stok RAM yükleyicisi, kernel, RAM dosya sistemi,
NAND imajı, kexec ve kurulum araçları hazırdır. Dosya derlemeniz veya ayrı ayrı
imaj seçmeniz gerekmez. Tam stok yedeği varsayılan olarak alınmaz.

Bu paket **MF297D / Turkcell B18** içindir. Yeni birleşik paketin çevrimdışı testleri
yapıldı; stoktan NAND'a baştan sona canlı kurulum testi henüz yapılmadı.
NAND yazılırken gücü kesmeyin. RESET kurtarması kurulup doğrulanmadan stok sistem silinmez.

### 1. Windows: Telnet'i aç

1. ZIP'i `C:\MF297D` içine çıkar. İçindeki `MF297D-Ilk-Kurulum` klasörünü aç.
2. `MF297D-Yerel-Yonetici.exe` dosyasını yönetici olarak çalıştır.
3. Modemin web panelinde çalışma modunu **Kablo Genişbant** yap.
4. WAN bağlantısını **Statik IP** seç: IP `192.168.50.2`, maske `255.255.255.0`,
   ağ geçidi ve iki DNS alanı `192.168.50.1`. **Uygula** ile kaydet.
5. PC'nin kablosunu modemin **WAN/LAN** portuna tak. Uygulamada fiziksel Ethernet
   kartını seçip **WAN servislerini başlat** düğmesine bas. Modemi yeniden başlat.
6. Altta modem bilgisi görününce parolayı **Parolayı kopyala** ile sakla;
   **sUser + LAN Telnet uygula** düğmesine bas. Tamamlanmasını bekle.
7. **WAN servislerini durdur** düğmesine bas, kabloyu modemin **LAN1/LAN2/LAN3**
   portuna taşı ve uygulamadaki **LAN kontrolü** düğmesiyle doğrula.

PC Ethernet adresi RAM/kurulum boyunca `192.168.1.2`, maske `255.255.255.0`
olmalı; Ethernet ağ geçidi ve DNS boş kalsın. Modem `192.168.1.1`.
Yönetici 1.0.7 pencere kapanırken eski Ethernet ayarını geri yüklemez.
Telnet zaten açıksa doğrudan ikinci adıma geçebilirsin.

### 2. Windows: stoktan RAM OpenWrt'ye geç

Güncel ilk kurulum ZIP’indeki `stock-ram` klasörü otomatik port seçimini içerir. Klasördeki dosyaları birlikte kullanın.

PowerShell'i **Yönetici olarak** aç. Aşağıdaki komutları **PC Windows'ta**, sırasıyla çalıştır:

```powershell
cd C:\MF297D\MF297D-Ilk-Kurulum\stock-ram
.\MF297D-Stok-RAM.exe --check
.\MF297D-Stok-RAM.exe --boot
```

Sorulduğunda birinci adımda sakladığın sUser parolasını gir.
Bu araç dosyaları Telnet üzerinden aktarır; **TFTP sunucusu ve stokta kexec kurmak
gerekmez**. Önce stok ARM32 yükleyicisi RAM'deki ARM64 OpenWrt'yi açar.
NAND ve ENV bu adımda yazılmaz. Açılması için yaklaşık 90 saniye bekle.

RAM aracı serbest TCP portunu otomatik seçer. Windows'un ayırabildiği eski
`18869` portu zorunlu değildir. Yalnız seçilen port ve modem IP'si için geçici
güvenlik duvarı izni eklenir, çıkışta kaldırılır. Modeme bağlanmadan doğrulama:
`--bundle-check` ve `--listen-test`. Yeni aktarım sürümü yerel sentetik testlerden
geçti; bu sürümle gerçek stoktan RAM geçişi yeniden denenmedi.

### 3. PC Ubuntu: hazır paketi aç ve cihazı hazırla

VMware Ubuntu veya WSL kullanabilirsin. VMware'de modemle konuşan ağ kartını
**Bridged**, fiziksel Ethernet'e bağlı yap; Ubuntu'daki modem bağlantısına
`192.168.1.3/24` ver, ağ geçidi/DNS girme. İnternet için ayrı NAT kartı kullanılabilir.
VMware'in modem bağlantısında yalnız NAT kullanma. WSL'de Windows Ethernet
`192.168.1.2/24` üzerinden modem adresine ulaşılabildiğini kontrol et.

Aynı ZIP'i Ubuntu'nun İndirilenler klasörüne koy. Şu komutları **PC Ubuntu
terminalinde** çalıştır; modem Telnet terminalinde değil:

```sh
sudo apt update
sudo apt install python3 python3-paramiko gcc-aarch64-linux-gnu libc6-dev-arm64-cross mtd-utils unzip
unzip ~/Downloads/MF297D-Ilk-Kurulum.zip -d ~/
cd ~/MF297D-Ilk-Kurulum
python3 stock/first_install.py prepare
```

ZIP başka klasördeyse `unzip` satırındaki yolu değiştir.
Kurucu hazır dosyaları kendisi seçer, SHA256 kontrolünü yapar ve cihazın MAC/ENV
verisiyle kendi kurulumunu oluşturur. Bu adım **flash yazmaz** ve tam stok yedeği
indirmez. Yalnız gerekli küçük cihaza özel girdiler `~/MF297D-ilk-kurulum`
içinde tutulur. Bu klasörü başka cihazda kullanma ve paylaşma.
İsteğe bağlı tam yedek için aynı komuta `--backup` eklenebilir.

### 4. PC Ubuntu: RESET kurtarmasını kur

```sh
cd ~/MF297D-Ilk-Kurulum
python3 stock/first_install.py recovery
```

**Bu adım kurtarma hacmini ve açılış ENV'sini yazar.** Stok işletim sistemi henüz
silinmez. Araç dosyaları SSH üzerinden kendisi aktarır; SCP/TFTP gerekmez.
İşlem sonunda modem yeniden başlar. Yaklaşık 90 saniye bekle.
Hata görürsen sonraki adıma geçme; hata çıktısını sakla.

### 5. RESET ile kurtarmanın açıldığını doğrula

1. Modemin fişini çıkar.
2. **RESET'e basılı tutarken** fişi tak.
3. Fişi taktıktan **7 saniye sonra RESET'i bırak**.
4. Yaklaşık 90 saniye bekle. Kablo LAN'da kalsın.
5. **PC Ubuntu** terminalinde çalıştır:

```sh
cd ~/MF297D-Ilk-Kurulum
python3 stock/first_install.py verify-reset
```

Bu komut fiziksel kurtarma açılışını doğrular. Başarılı olmadan NAND kurulumuna geçilmez.

### 6. PC Ubuntu: OpenWrt'yi NAND'a kur

```sh
cd ~/MF297D-Ilk-Kurulum
python3 stock/first_install.py nand
```

**Bu adım stok OS hacimlerini kaldırıp OpenWrt'yi yazar.** İşlem boyunca güç ve
Ethernet bağlantısı kesilmemeli. Bootloader, ART/MAC, radyo firmware'leri ve
RESET kurtarma hacmi korunur. Stokla dual boot kurulmaz.
Yeniden açıldıktan sonra <http://192.168.1.1> adresine girip root parolası belirle.

Sonraki LuCI güncellemelerinde yalnız **`...-sysupgrade.bin`** kullanılır.
Paketin `...-nand.bin` dosyası ilk kurucu içindir; LuCI'ye yüklenmez.

### İlk kurulumdan sonra sysupgrade hazır

Bu paket normal NAND açılışını doğrudan **fit-v1** düzeninde kurar. Sysupgrade
betikleri ve doğrulama programı firmware'in kendi rootfs'i içindedir. İlk kurulumdan
sonra ek ENV geçişi veya destek dosyası yüklemesi gerekmez. LuCI'den yalnız
`...-sysupgrade.bin` yükle; `...-nand.bin` ilk kurucuya aittir.

Daha önce indirilen eski paketler otomatik olarak güncellenmez. Çalışan eski
kurulum için [tek seferlik geçiş](https://github.com/ozgunokan/ZTE-MF297D-OpenWRT/blob/main/docs/SYSUPGRADE-BOOTSTRAP.md) uygulanır;
bu belge yeni paketle ilk kurulum yapanlar için gerekli değildir.

### Bu pakette düzeltilenler

- Yönetici 1.0.7: Ethernet adresinin hazır olmasını bekleme, NIC seçimini koruma,
  paket yakalama protokollerini önceden yükleme ve 8015 ACS desteği.
- Uygulama içinde numaralı yönergeler; modem gelince bekleme animasyonunun durması.
- Pencere kapanırken Ethernet'i eski ayara döndürmenin kaldırılması.
- Stok RAM aktarımında `noclobber` ayarının sonraki komutlara sızmasının düzeltilmesi;
  USB/remoteproc sysfs yazımlarında açık yönlendirme.
- Bakım/RAM çekirdeklerinde `maxcpus=1 nr_cpus=1` açılış ayarı.
- Tam stok yedeği zorunluluğunun kaldırılması ve hazır dosyaları seçen kurulum komutları.

Bu ZIP'teki firmware, 20 Kasım temel imajlarıdır. Sonradan kaynaklara eklenen
Xray/TSO/GRO performans yamaları için güncel kaynaklardan yeniden derleme gerekir;
kurulum araçlarının güncellenmesi yeni firmware derlendiği anlamına gelmez.

## Kaynak ve test

`loader/` ARM32 modül, ARM64 shim ve aktarım yardımcılarının kaynaklarını içerir.
Sabit paketi Zig ile yeniden derlemek: `python stock/build.py --bundle PAKET --zig ZIG_YOLU`.
Kernel/rootfs kaynak reçetesi `nss/` altındadır. `tests/test_handoff.py` gerçek
derlenmiş geçiş kodunu Unicorn ile çalıştırır; Capstone/Unicorn gerekir.
Yeni image/DTB ile eski sabit modül karıştırılmaz; CRC ve bellek tablosu birlikte üretilmelidir.

## Zaten bu projenin OpenWrt'si kuruluysa

Stok kurucusunu yeniden çalıştırma. [Mevcut NAND sistemini güncelleme ve temiz derleme](docs/NSS-GUNCELLEME.md)
anlatımını kullan. Kullanımdaki cihazda CPU ve LED düzeltmeleri ayrıca kalıcı kurulmuştur.

## Ubuntu / VMware Ubuntu'da derleme

Mevcut derleme alanında seçtiğin paketler korunur:

```sh
cd ~/MF297D
git pull
cd ~/build-mf297d-nand
cp .config .config.backup
make menuconfig
JOBS=8 sh ~/MF297D/nss/build.sh nand "$PWD"
```

Arayüze yükleyeceğin dosya `bin/mf297d/openwrt-mf297d-nss-sysupgrade.bin`.
Derlemek modeme kendiliğinden yazmaz. [Temiz alan kurulumu](docs/NSS-GUNCELLEME.md#3-ubuntuda-paket-ekleyip-derleme),
[sysupgrade adımları ve korunan bölümler](docs/SYSUPGRADE.md), lisanslar [NOTICE](NOTICE.md).

## LAN port adları

29 Kasım kaynaklarında port adları kasadaki yazıyla eşleşir:

| Kasadaki port | OpenWrt adı |
| --- | --- |
| LAN1 | `lan1` |
| LAN2 | `lan2` |
| LAN3 | `lan3` |
| WAN | `wan` |

Üç LAN portunun TSO desteği aynı derlemeye dahildir. Eski derleme alanlarında
`nss/build.sh` port etiketlerini de günceller; diğer DTS ayarlarını korur.
Yeni kaynakların etkili olması için firmware yeniden derlenmelidir.
[Port eşlemesi ve doğrulama ayrıntıları](nss/HOST-TX-TUNING.md#enclosure-labels).

## NFC donanım hattı

NFC uygulamasının çipe ulaşabilmesi için eksik I²C denetleyicisi ve GPIO33/34
pin ayarları eklendi. Güncel `nss/build.sh` mevcut derleme alanına bu düzeltmeyi
de uygular. NFC uygulaması ile `i2c-tools` ayrıca seçili olmalıdır.
[Donanım düzeltmesi ve test kapsamı](nss/NFC.md).
