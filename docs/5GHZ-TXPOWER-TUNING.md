# ZTE MF297D 5 GHz (QCN6122) TX Gücü ve NSS RPS İyileştirme Rehberi

Bu doküman isteğe bağlıdır; imaj varsayılanlarını değiştirmez. MF297D'de 5 GHz bandının neden `18.00 dBm` (`63 mW`) seviyesinde sınırlı kaldığını, neden `2.4 GHz` (`20.00 dBm`) gerisinde kalabildiğini ve bunun güvenli biçimde nasıl `22.00 dBm` (`158 mW`) seviyesine yükseltileceğini açıklar.

## 1. Kök Neden

Canlı testlerde `/etc/config/wireless` üzerinde `country='PA'` (regülasyon limiti `30 dBm`) ve `txpower='30'` ayarlansa dahi `QCN6122` (`phy1-ap0`) çıkışı değişmemektedir:

- `iw dev phy1-ap0 info`: `txpower 18.00 dBm`
- `/sys/kernel/debug/ath11k/ahb-b00a040.wifi/mac0/fw_stats/pdev_stats`: `Channel TX power 37` (`18.5 dBm`, 0.5 dBm birim)
- `iw dev phy1-ap0 set txpower fixed 2400` / `limit 3000`, Kanal `149` ve `country='TR'` geçişlerinin tümünde çıkış `18.00 dBm` (`37`) olarak kalır.
- Karşılaştırma olarak `2.4 GHz` (`IPQ5018`, `phy0-ap0`, `country='TR'`) `20.00 dBm` (`Channel TX power 40`) çıkış verir.

### BDF (`bdwlan.b60`) Hedef Güç Tablosu
Stok `wifi_fw` imajından alınan `qcn6122/bdwlan.b60` (`board.bin` ve `cal-ahb-b00a040.wifi.bin` tabanı) içinde CTL tavanı (`0xce00..0xdf6c`) `0x3f` olmasına rağmen `0x47be..0x4cb2` hedef güç tablosu düşük değerlerle programlanmıştır:

- Düşük MCS tavanı: `0x3e` (`62 × 0.25 = 15.50 dBm` / zincir; 2x2 MIMO `+3 dB` ile **`18.5 dBm`** toplam).
- Yüksek MCS / geniş kanal (HE80 MCS 9–11): `0x24` (`9.0 dBm` / zincir) ve `0x20` (`8.0 dBm` / zincir).

Stok `wifi_fw` içindeki Qualcomm `bdwlan.b50` referansıyla aynı BDF tasarımında bu tavan `0x4e` (`19.50 dBm` / zincir → **`22.5 dBm`** toplam) seviyesindedir.

## 2. Güvenlik ve Regülasyon Sınırları

- `country='PA'` veya başka bir ülke kodundaki `30 dBm` yasal tavanı, `QCN6122` donanımının fiziksel olarak verebileceği güç anlamına gelmez.
- 2x2 MIMO'da toplam `30 dBm` için zincir başına `~27 dBm` gerekir; aşırı değer girilmesi PA doyumu, EVM bozulması, yüksek MCS'lerde `FCS` hatası/hız düşüşü ve aşırı ısınma yaratır.
- Bu nedenle varsayılan yama **`+4.0 dB` (`+0x10` çeyrek-dBm, maksimum `0x4e` = `19.5 dBm`/zincir → `22.5 dBm` toplam)** ile sınırlanır; hem `bdwlan.b50` referansı hem de ETSI `23 dBm` sınırı içinde kalır.
- Bulunduğunuz ülkenin Wi-Fi çıkış gücü ve kanal regülasyonlarına uyun; kalıcı FLASH (`0:ART`) veya `/rom` bölümlerine yazmayın.

## 3. Uygulama Adımları

### 3.1. Router Üzerindeki Dosyaları Yedekleyin
Cihazda hem `cal-ahb-b00a040.wifi.bin` hem `board.bin` dosyalarının yedeğini alın (`board_id 0xff` durumunda yalnızca caldata'yı yamalamak `18.00 dBm` sınırını kaldırmamaktadır):

```sh
cp /lib/firmware/ath11k/QCN6122/hw1.0/cal-ahb-b00a040.wifi.bin /root/cal-ahb-b00a040.wifi.bin.orig
cp /lib/firmware/ath11k/QCN6122/hw1.0/board.bin /root/board.bin.orig
sha256sum /root/cal-ahb-b00a040.wifi.bin.orig /root/board.bin.orig
```

İki dosyayı çalışma makinenize indirin:
```sh
ssh root@<router_ip> "cat /root/cal-ahb-b00a040.wifi.bin.orig" > cal-ahb-b00a040.wifi.bin.orig
ssh root@<router_ip> "cat /root/board.bin.orig" > board.bin.orig
```

### 3.2. `tools/patch_qcn6122_txpower.py` ile Yamalayın
```sh
python3 tools/patch_qcn6122_txpower.py cal-ahb-b00a040.wifi.bin.orig -o cal-ahb-b00a040.wifi.bin.patched
python3 tools/patch_qcn6122_txpower.py board.bin.orig -o board.bin.patched
```

Araç yalnızca `131,072` bayt boyutunu ve `xor16 == 0xFFFF` bütünlüğünü doğruladıktan sonra `0x47be..0x4cb2` aralığındaki `0x01..0x3e` değerlerini günceller ve `0x0a..0x0b` toplam kontrolünü yeniden hesaplar.

### 3.3. Yamalı Dosyaları Yükleyin ve Doğrulayın
```sh
cat cal-ahb-b00a040.wifi.bin.patched | ssh root@<router_ip> "cat > /tmp/cal-ahb-b00a040.wifi.bin.patched && sha256sum /tmp/cal-ahb-b00a040.wifi.bin.patched"
cat board.bin.patched | ssh root@<router_ip> "cat > /tmp/board.bin.patched && sha256sum /tmp/board.bin.patched"
```
SHA-256 çıktıları eşleştikten sonra router üzerinde kurup yeniden başlatın:
```sh
cp /tmp/cal-ahb-b00a040.wifi.bin.patched /lib/firmware/ath11k/QCN6122/hw1.0/cal-ahb-b00a040.wifi.bin
cp /tmp/board.bin.patched /lib/firmware/ath11k/QCN6122/hw1.0/board.bin
chmod 644 /lib/firmware/ath11k/QCN6122/hw1.0/cal-ahb-b00a040.wifi.bin /lib/firmware/ath11k/QCN6122/hw1.0/board.bin
rm -f /tmp/cal-ahb-b00a040.wifi.bin.patched /tmp/board.bin.patched
sync && reboot
```

## 4. Kalıcı NSS RPS Ayarı

`/etc/config/nss` varsayılanında `option enable_rps '0'` gelir (`/etc/sysctl.d/` erken çalıştığı için `dev.nss.rps.enable` kalıcı olmaz). `/etc/init.d/qca-nss-drv` servisi doğrudan UCI'daki ayarı uygular:

```sh
uci set nss.general.enable_rps='1'
uci commit nss
sysctl -w dev.nss.rps.enable=1
```

## 5. Doğrulama ve Geri Alma

Reboot sonrasında:
- `iw dev phy1-ap0 info`: `txpower 22.00 dBm`
- `pdev_stats` `Channel TX power`: `45` (`22.5 dBm`)
- `sysctl dev.nss.rps`: `dev.nss.rps.enable = 1` (`/proc/interrupts` üzerinde `nss_queue1` aktif)
- `dmesg | grep -iE 'ath11k|qcn6122|fail|err'`: hatasız yükleme

Orijinale dönmek için:
```sh
cp /root/cal-ahb-b00a040.wifi.bin.orig /lib/firmware/ath11k/QCN6122/hw1.0/cal-ahb-b00a040.wifi.bin && \
cp /root/board.bin.orig /lib/firmware/ath11k/QCN6122/hw1.0/board.bin && \
uci set nss.general.enable_rps='0' && uci commit nss && sync && reboot
```
