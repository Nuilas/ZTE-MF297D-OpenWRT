# İlk kurulum paketi — 1 Aralık 2026

[Güncel birleşik ZIP](https://github.com/ozgunokan/ZTE-MF297D-OpenWRT/releases/download/mf297d-2026.11.28-install-kit/MF297D-Ilk-Kurulum.zip)

- Yönetici **1.0.7**: cihaz başına ayrı temizlik kayıtları, eski kaydı koruyarak
  taşıma, geçici IP/soket erişim reddinde bekleme ve aşama/port bilgili hatalar.
- Stok RAM aracı: **tcp-port-argument-v2**, otomatik serbest TCP portu, PC ve
  modem yardımcısında aynı port, yalnız seçilen port ve modem IP'sine geçici
  Windows güvenlik duvarı izni. Sabit TCP 18869 zorunluluğu kaldırıldı.
- EXE, ramfetch ve manifest aynı birleşik ZIP'te güncel; ayrı düzeltme paketi
  gerekmez. Bağımsız yönetici ve RAM indirmeleri de aynı sürümlere güncellendi.
- Kurulum yönergeleri, kaynaklar, INSTALL-VERSION.json ve SHA256 listeleri yenilendi.

## Doğrulama

139 paket dosyası, ZIP CRC ve SHA256 kontrolleri geçti. Yönetici için 28 test,
EXE arayüz açılışı ve gerçek yerel TCP bağlama kontrolleri geçti. RAM aktarımında
5 Python testi ve 3 yerel C testi geçti; sentetik veri aktarımı ve dosya üzerine
yazmama kontrol edildi. Yeni EXE'nin paket kontrolü ve Windows otomatik port
dinleyicisi modeme bağlanmadan doğrulandı.

Firmware imajları, DTB ve geçiş modülleri önceki kurulum paketindekiyle birebir
aynıdır; temel firmware **20 Kasım 2026** sürümüdür. Bu bir firmware derlemesi
güncellemesi değildir. Yeni birleşik paketle stoktan NAND'a baştan sona canlı
kurulum ve yeni aktarım sürümüyle stoktan RAM boot henüz yeniden denenmedi.

| Dosya | SHA256 |
| --- | --- |
| MF297D-Ilk-Kurulum.zip | `a8a918bd5ab995c69edf0be800d16b917f281b021a93e9c943c05493ba86d74b` |
| MF297D-Stok-RAM.zip | `a74947f78889cfe2ecc345ec61322049aadc44e4763e42d859f58beb7e5cc873` |
| MF297D-Yerel-Yonetici.exe | `dc32ac157c3d0d05a332a4968c9691f5598667c3511a09a7477d5627bb349d31` |
