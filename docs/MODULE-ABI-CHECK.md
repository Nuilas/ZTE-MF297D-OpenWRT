# Eski modül önbelleğini yakalama

3 Aralık 2026 tarihli incelemede, `perf` seçili mevcut derleme alanında
çekirdekle uyumsuz 19 harici modül bulundu. Hepsinin `vermagic` metni
`6.18.60 SMP mod_unload aarch64` idi; buna rağmen
`.gnu.linkonce.this_module` bölümü eski modüllerde **704**, güncel çekirdeğin
QMI sürücüsünde **1088** bayttı. Cihaz bu modülleri yüklemeyi reddediyordu.
Bu nedenle Wi-Fi/NSS çalışmıyordu. Sadece kernel sürümü veya dosya SHA256'sını
kontrol etmek, bu tip derleme önbelleği uyumsuzluğunu yakalamaz.

`nss/tools/package-build.py` artık paketlemeden önce
`nss/tools/check-module-abi.py` çalıştırır. Denetim, yeni derlenen çekirdeğin
`qmi_wwan.ko` dosyasını referans alır; imaja gidecek modüllerde mimari,
`vermagic` ve modül yapısı boyutunu karşılaştırır. Uyuşmazlıkta yeni firmware
paketlemez. Bu, kernel sembol CRC'lerinin ve canlı donanım testinin yerine geçmez.

Elle kontrol:

```sh
python3 ~/MF297D/nss/tools/check-module-abi.py ~/build-mf297d-nand
```

Bu cihazın alanında aşağıdaki paketlerin derleme çıktıları temizlenip yeniden
derlendi. Kaynak yamaları, `.config` ve `files` klasörü korunur:

```sh
cd ~/build-mf297d-nand
set -e
for package in \
 package/kernel/mac80211 \
 package/kernel/gpio-button-hotplug \
 package/kernel/qca-dsa-nss \
 package/kernel/qca-dwmac-nss \
 package/kernel/qca8337-nss \
 package/kernel/rtl8367s-nss \
 package/feeds/nss/qca-nss-clients \
 package/feeds/nss/qca-nss-drv \
 package/feeds/nss/qca-nss-ecm; do
 make -j1 "$package/clean"
done
JOBS=3 XRAY_TLS_BATCH=1 sh ~/MF297D/nss/build.sh nand "$PWD"
```

Temizleme her derlemede gerekmez; bu örnek tespit edilen uyumsuz modüller içindir.
Sonraki kontrolde 133 modülün tamamı 1088 baytlık referansla eşleşti.
Denetleyicinin beş çevrimdışı testi:

```sh
python3 nss/tests/test_module_abi.py
```
