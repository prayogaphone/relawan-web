# Situs Relawan

Beranda, cara main, dan wiki game Relawan. Situs statis di GitHub Pages: https://prayogaphone.github.io/relawan-web/

Kode game ada di repo lain yang private. Jangan taruh kode atau aset mentah game di sini.

## Merilis versi game baru

1. Buat Release baru dengan tag versi, misalnya `v0.3.0`.
2. Lampirkan zip berisi `Relawan.exe` dengan nama persis `Relawan-windows.zip`. Tombol Download selalu mengambil berkas dengan nama ini dari Release terbaru.
3. Sesuaikan `cara-main.html`, daftar "Yang bisa dimainkan sekarang" di `index.html`, dan `data/prototipe.json`.

Versi dan ukuran di beranda terisi otomatis dari Release terbaru.

## Memperbarui wiki

1. Unduh sheet desain sebagai .xlsx.
2. `pip install openpyxl`, lalu `python3 tools/buat_data.py sheet.xlsx`.

Skrip menulis `data/wiki.json` dan berhenti dengan pesan kalau ada tautan putus atau nama di `data/prototipe.json` yang tidak cocok.

## Melihat di komputer sendiri

`python3 -m http.server`, lalu buka http://localhost:8000.
