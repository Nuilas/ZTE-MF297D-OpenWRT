# MF297D ilk kurulum

## Stok MF297D B18: ilk kurulum

**Tek paket: [MF297D-Ilk-Kurulum.zip](https://github.com/ozgunokan/ZTE-MF297D-OpenWRT/releases/tag/mf297d-2026.11.28-install-kit).**
ZIP içinde yönetici 1.0.5, düzeltilmiş stok RAM yükleyicisi, kernel, RAM dosya sistemi,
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
Yönetici 1.0.5 pencere kapanırken eski Ethernet ayarını geri yüklemez.
Telnet zaten açıksa doğrudan ikinci adıma geçebilirsin.

### 2. Windows: stoktan RAM OpenWrt'ye geç

Önce [RAM aktarım portu düzeltme paketini](https://github.com/ozgunokan/ZTE-MF297D-OpenWRT/releases/download/mf297d-2026.11.28-install-kit/MF297D-Stok-RAM-Port-Fix.zip) indir. ZIP'teki `stock-ram` klasörünün tamamını kullan; yalnız EXE'yi değiştirme. Kernel ve geçiş modülleri aynı kalır; EXE, aktarım yardımcısı ve manifest birlikte güncellenir.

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

Aktarım portu otomatik seçilir ve ekrana yazılır. Windows'un ayırabildiği eski
`18869` portu zorunlu değildir. Araç yalnız seçilen TCP portuna, PC `192.168.1.2`
ve modem `192.168.1.1` arasında geçici güvenlik duvarı izni ekleyip çıkışta kaldırır.
Modeme bağlanmadan dosya kontrolü için `--bundle-check`, yerel port kontrolü için
`--listen-test` kullanılabilir. Yeni aktarım sürümü yerel sentetik testlerden geçti;
bu sürümle gerçek stoktan RAM geçişi yeniden denenmedi.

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

- Yönetici 1.0.5: Ethernet adresinin hazır olmasını bekleme, NIC seçimini koruma,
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
