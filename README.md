# ZTE MF297D — OpenWrt + NSS ve LuCI güncelleme

## Xray/VPN performans düzeltmeleri (kaynak güncellemesi)

Sorumluluk reddi. Cihazın bilinen bir brick kurtarma yöntemi yok. Uart erişimi bulamadık. Cihazınızı brick ederseniz çöp etmiş olursunuz. Sorumluluk tamamen size aittir.

MF297D NSS için IPv4 TX checksum, NSS sahibiyle uyumlu TSO kontrolü ve WAN
GRO/GSO durum düzeltmesi eklendi. Özgün Xray ile ölçümler:

- TTL 64 açık uzun internet VPN testleri: **345–438 Mbps**; 438 Mbps sabit hız değildir.
- Geçici CPU1 yerleşimiyle en yüksek: **473 Mbps**; sürekli hız garantisi değildir.
- Yaklaşık **202 Mbps** sabit VPN trafiğinde ortalama **%52 CPU**.
- Ayrı yerel TLS/VLESS Vision testi: **574 Mbps**; internet hızı değildir.

Canlı test LAN1 ve IPv4 üzerinde yapıldı. Servis yeniden başlatma, otomatik
tekrar uygulama, yanlış çekirdek kimliğini reddetme ve geri alma doğrulandı.
Yeniden açılış sonuçları ve test kapsamı
[VPN/TTL doğrulama belgesinde](docs/VPN-TTL-VALIDATION.md).
CPU sabitleme veya değiştirilmiş Xray kalıcı olarak eklenmedi.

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
ZIP iÃ§inde yÃ¶netici 1.0.5, dÃ¼zeltilmiÅŸ stok RAM yÃ¼kleyicisi, kernel, RAM dosya sistemi,
NAND imajÄ±, kexec ve kurulum araÃ§larÄ± hazÄ±rdÄ±r. Dosya derlemeniz veya ayrÄ± ayrÄ±
imaj seÃ§meniz gerekmez. Tam stok yedeÄŸi varsayÄ±lan olarak alÄ±nmaz.

Bu paket **MF297D / Turkcell B18** iÃ§indir. Yeni birleÅŸik paketin Ã§evrimdÄ±ÅŸÄ± testleri
yapÄ±ldÄ±; stoktan NAND'a baÅŸtan sona canlÄ± kurulum testi henÃ¼z yapÄ±lmadÄ±.
NAND yazÄ±lÄ±rken gÃ¼cÃ¼ kesmeyin. RESET kurtarmasÄ± kurulup doÄŸrulanmadan stok sistem silinmez.

### 1. Windows: Telnet'i aÃ§

1. ZIP'i `C:\MF297D` iÃ§ine Ã§Ä±kar. Ä°Ã§indeki `MF297D-Ilk-Kurulum` klasÃ¶rÃ¼nÃ¼ aÃ§.
2. `MF297D-Yerel-Yonetici.exe` dosyasÄ±nÄ± yÃ¶netici olarak Ã§alÄ±ÅŸtÄ±r.
3. Modemin web panelinde Ã§alÄ±ÅŸma modunu **Kablo GeniÅŸbant** yap.
4. WAN baÄŸlantÄ±sÄ±nÄ± **Statik IP** seÃ§: IP `192.168.50.2`, maske `255.255.255.0`,
   aÄŸ geÃ§idi ve iki DNS alanÄ± `192.168.50.1`. **Uygula** ile kaydet.
5. PC'nin kablosunu modemin **WAN/LAN** portuna tak. Uygulamada fiziksel Ethernet
   kartÄ±nÄ± seÃ§ip **WAN servislerini baÅŸlat** dÃ¼ÄŸmesine bas. Modemi yeniden baÅŸlat.
6. Altta modem bilgisi gÃ¶rÃ¼nÃ¼nce parolayÄ± **ParolayÄ± kopyala** ile sakla;
   **sUser + LAN Telnet uygula** dÃ¼ÄŸmesine bas. TamamlanmasÄ±nÄ± bekle.
7. **WAN servislerini durdur** dÃ¼ÄŸmesine bas, kabloyu modemin **LAN1/LAN2/LAN3**
   portuna taÅŸÄ± ve uygulamadaki **LAN kontrolÃ¼** dÃ¼ÄŸmesiyle doÄŸrula.

PC Ethernet adresi RAM/kurulum boyunca `192.168.1.2`, maske `255.255.255.0`
olmalÄ±; Ethernet aÄŸ geÃ§idi ve DNS boÅŸ kalsÄ±n. Modem `192.168.1.1`.
YÃ¶netici 1.0.5 pencere kapanÄ±rken eski Ethernet ayarÄ±nÄ± geri yÃ¼klemez.
Telnet zaten aÃ§Ä±ksa doÄŸrudan ikinci adÄ±ma geÃ§ebilirsin.

### 2. Windows: stoktan RAM OpenWrt'ye geÃ§

PowerShell'i aÃ§. AÅŸaÄŸÄ±daki komutlarÄ± **PC Windows'ta**, sÄ±rasÄ±yla Ã§alÄ±ÅŸtÄ±r:

```powershell
cd C:\MF297D\MF297D-Ilk-Kurulum\stock-ram
.\MF297D-Stok-RAM.exe --check
.\MF297D-Stok-RAM.exe --boot
```

SorulduÄŸunda birinci adÄ±mda sakladÄ±ÄŸÄ±n sUser parolasÄ±nÄ± gir.
Bu araÃ§ dosyalarÄ± Telnet Ã¼zerinden aktarÄ±r; **TFTP sunucusu ve stokta kexec kurmak
gerekmez**. Ã–nce stok ARM32 yÃ¼kleyicisi RAM'deki ARM64 OpenWrt'yi aÃ§ar.
NAND ve ENV bu adÄ±mda yazÄ±lmaz. AÃ§Ä±lmasÄ± iÃ§in yaklaÅŸÄ±k 90 saniye bekle.

### 3. PC Ubuntu: hazÄ±r paketi aÃ§ ve cihazÄ± hazÄ±rla

VMware Ubuntu veya WSL kullanabilirsin. VMware'de modemle konuÅŸan aÄŸ kartÄ±nÄ±
**Bridged**, fiziksel Ethernet'e baÄŸlÄ± yap; Ubuntu'daki modem baÄŸlantÄ±sÄ±na
`192.168.1.3/24` ver, aÄŸ geÃ§idi/DNS girme. Ä°nternet iÃ§in ayrÄ± NAT kartÄ± kullanÄ±labilir.
VMware'in modem baÄŸlantÄ±sÄ±nda yalnÄ±z NAT kullanma. WSL'de Windows Ethernet
`192.168.1.2/24` Ã¼zerinden modem adresine ulaÅŸÄ±labildiÄŸini kontrol et.

AynÄ± ZIP'i Ubuntu'nun Ä°ndirilenler klasÃ¶rÃ¼ne koy. Åu komutlarÄ± **PC Ubuntu
terminalinde** Ã§alÄ±ÅŸtÄ±r; modem Telnet terminalinde deÄŸil:

```sh
sudo apt update
sudo apt install python3 python3-paramiko gcc-aarch64-linux-gnu libc6-dev-arm64-cross mtd-utils unzip
unzip ~/Downloads/MF297D-Ilk-Kurulum.zip -d ~/
cd ~/MF297D-Ilk-Kurulum
python3 stock/first_install.py prepare
```

ZIP baÅŸka klasÃ¶rdeyse `unzip` satÄ±rÄ±ndaki yolu deÄŸiÅŸtir.
Kurucu hazÄ±r dosyalarÄ± kendisi seÃ§er, SHA256 kontrolÃ¼nÃ¼ yapar ve cihazÄ±n MAC/ENV
verisiyle kendi kurulumunu oluÅŸturur. Bu adÄ±m **flash yazmaz** ve tam stok yedeÄŸi
indirmez. YalnÄ±z gerekli kÃ¼Ã§Ã¼k cihaza Ã¶zel girdiler `~/MF297D-ilk-kurulum`
iÃ§inde tutulur. Bu klasÃ¶rÃ¼ baÅŸka cihazda kullanma ve paylaÅŸma.
Ä°steÄŸe baÄŸlÄ± tam yedek iÃ§in aynÄ± komuta `--backup` eklenebilir.

### 4. PC Ubuntu: RESET kurtarmasÄ±nÄ± kur

```sh
cd ~/MF297D-Ilk-Kurulum
python3 stock/first_install.py recovery
```

**Bu adÄ±m kurtarma hacmini ve aÃ§Ä±lÄ±ÅŸ ENV'sini yazar.** Stok iÅŸletim sistemi henÃ¼z
silinmez. AraÃ§ dosyalarÄ± SSH Ã¼zerinden kendisi aktarÄ±r; SCP/TFTP gerekmez.
Ä°ÅŸlem sonunda modem yeniden baÅŸlar. YaklaÅŸÄ±k 90 saniye bekle.
Hata gÃ¶rÃ¼rsen sonraki adÄ±ma geÃ§me; hata Ã§Ä±ktÄ±sÄ±nÄ± sakla.

### 5. RESET ile kurtarmanÄ±n aÃ§Ä±ldÄ±ÄŸÄ±nÄ± doÄŸrula

1. Modemin fiÅŸini Ã§Ä±kar.
2. **RESET'e basÄ±lÄ± tutarken** fiÅŸi tak.
3. FiÅŸi taktÄ±ktan **7 saniye sonra RESET'i bÄ±rak**.
4. YaklaÅŸÄ±k 90 saniye bekle. Kablo LAN'da kalsÄ±n.
5. **PC Ubuntu** terminalinde Ã§alÄ±ÅŸtÄ±r:

```sh
cd ~/MF297D-Ilk-Kurulum
python3 stock/first_install.py verify-reset
```

Bu komut fiziksel kurtarma aÃ§Ä±lÄ±ÅŸÄ±nÄ± doÄŸrular. BaÅŸarÄ±lÄ± olmadan NAND kurulumuna geÃ§ilmez.

### 6. PC Ubuntu: OpenWrt'yi NAND'a kur

```sh
cd ~/MF297D-Ilk-Kurulum
python3 stock/first_install.py nand
```

**Bu adÄ±m stok OS hacimlerini kaldÄ±rÄ±p OpenWrt'yi yazar.** Ä°ÅŸlem boyunca gÃ¼Ã§ ve
Ethernet baÄŸlantÄ±sÄ± kesilmemeli. Bootloader, ART/MAC, radyo firmware'leri ve
RESET kurtarma hacmi korunur. Stokla dual boot kurulmaz.
Yeniden aÃ§Ä±ldÄ±ktan sonra <http://192.168.1.1> adresine girip root parolasÄ± belirle.

Sonraki LuCI gÃ¼ncellemelerinde yalnÄ±z **`...-sysupgrade.bin`** kullanÄ±lÄ±r.
Paketin `...-nand.bin` dosyasÄ± ilk kurucu iÃ§indir; LuCI'ye yÃ¼klenmez.

### Bu pakette dÃ¼zeltilenler

- YÃ¶netici 1.0.5: Ethernet adresinin hazÄ±r olmasÄ±nÄ± bekleme, NIC seÃ§imini koruma,
  paket yakalama protokollerini Ã¶nceden yÃ¼kleme ve 8015 ACS desteÄŸi.
- Uygulama iÃ§inde numaralÄ± yÃ¶nergeler; modem gelince bekleme animasyonunun durmasÄ±.
- Pencere kapanÄ±rken Ethernet'i eski ayara dÃ¶ndÃ¼rmenin kaldÄ±rÄ±lmasÄ±.
- Stok RAM aktarÄ±mÄ±nda `noclobber` ayarÄ±nÄ±n sonraki komutlara sÄ±zmasÄ±nÄ±n dÃ¼zeltilmesi;
  USB/remoteproc sysfs yazÄ±mlarÄ±nda aÃ§Ä±k yÃ¶nlendirme.
- BakÄ±m/RAM Ã§ekirdeklerinde `maxcpus=1 nr_cpus=1` aÃ§Ä±lÄ±ÅŸ ayarÄ±.
- Tam stok yedeÄŸi zorunluluÄŸunun kaldÄ±rÄ±lmasÄ± ve hazÄ±r dosyalarÄ± seÃ§en kurulum komutlarÄ±.

Bu ZIP'teki firmware, 20 KasÄ±m temel imajlarÄ±dÄ±r. Sonradan kaynaklara eklenen
Xray/TSO/GRO performans yamalarÄ± iÃ§in gÃ¼ncel kaynaklardan yeniden derleme gerekir;
kurulum araÃ§larÄ±nÄ±n gÃ¼ncellenmesi yeni firmware derlendiÄŸi anlamÄ±na gelmez.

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
