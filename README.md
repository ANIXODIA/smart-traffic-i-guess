# Smart Traffic ESP32 Dashboard

## Menjalankan
    pip install -r requirements.txt
    streamlit run app_local.py      # versi tanpa database

Versi MySQL: jalankan `CREATE DATABASE smart_traffic;`, salin
`.streamlit/secrets.toml.example` menjadi `secrets.toml`, lalu `streamlit run app_mysql.py`.

## Menyambungkan ESP32
1. Unggah `firmware/sketch.ino` bersama `firmware/telemetry.h` (satu folder bernama `sketch`).
2. USB: isi port (COM3, /dev/ttyUSB0). Tutup Serial Monitor terlebih dahulu.
3. WiFi: isi SSID/password di telemetry.h, lalu isi IP ESP32 di dashboard
   (lihat daftar perangkat di router). Laptop dan ESP32 harus satu jaringan.
4. Simulasi: Wokwi di browser tidak bisa diakses dashboard. Gunakan Wokwi for VS Code,
   tambahkan `rfc2217ServerPort = 4000` di wokwi.toml, pilih USB Serial,
   isi `rfc2217://localhost:4000`.

## Peringatan untuk perangkat fisik
- HC-SR04 umumnya butuh 5 V. Pin ECHO lalu keluar 5 V, jadi WAJIB pakai pembagi tegangan
  (misal 1 kΩ dan 2 kΩ) sebelum masuk ESP32. diagram.json hanya cocok untuk simulasi.
- Pasang resistor 220-330 Ω pada setiap LED.

## Arti data
- Jumlah orang/kendaraan = hitungan kejadian objek masuk zona deteksi (bukan identifikasi
  orang/kendaraan), diperiksa tiap 0,5 detik, reset saat ESP32 restart.
- Objek yang lewat lebih cepat dari selang baca bisa terlewat.

## Struktur
dashboard.py (tampilan), sources.py (ESP32 & demo), storage.py (CSV/MySQL).
