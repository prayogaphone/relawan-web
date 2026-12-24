# Situs Relawan

Beranda, cara main, dan wiki game Relawan. Situs statis di GitHub Pages: https://prayogaphone.github.io/relawan-web/

Kode game ada di repo lain yang private. Jangan taruh kode atau aset mentah game di sini.

## Merilis versi game baru

1. Taruh zip berisi `Relawan.exe` di `unduh/`, misalnya `unduh/Relawan-0.4.10-windows.zip`, dan hapus zip versi lama. Batas GitHub 100 MB per berkas.
2. Ganti nama berkas dan tulisan versi di `index.html`, `cara-main.html`, dan `panduan.html` (cari nomor versi lama).
3. Sesuaikan isi `panduan.html` (detail) dan `cara-main.html` (ringkas dan bergambar; angka damage dan contoh build diukur di 0.4.8) dan daftar "Yang bisa dimainkan sekarang" di `index.html`.
4. Dari folder repo game, jalankan `godot --headless --path . -s <situs>/tools/dump.gd -- <situs>/data/game.json`, sesuaikan `data/catatan.json`, lalu buat ulang data wiki.
5. Naikkan `?v=` di halaman kalau `assets/gaya.css` atau `assets/wiki.js` berubah.

Zip lama tetap ada di riwayat git, jadi repo membesar sekitar 90 MB tiap versi. Kalau sudah terasa berat, pindahkan unduhan ke GitHub Releases.

## Memperbarui wiki

1. Unduh sheet desain sebagai .xlsx.
2. `pip install openpyxl`, lalu `python3 tools/buat_data.py sheet.xlsx`.

Sheet berisi rancangan game penuh, `data/game.json` berisi yang sudah ada di game. Wiki menampilkan keduanya.

Contoh build sengaja tidak masuk wiki. Tiga contohnya ada di `cara-main.html`.

Skrip menulis `data/wiki.json` dan berhenti dengan pesan kalau ada tautan putus atau isi game yang tidak punya halaman.

## Melihat di komputer sendiri

`python3 -m http.server`, lalu buka http://localhost:8000.
