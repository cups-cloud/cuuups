# GEOLOGIC — Aplikasi Digital Pemetaan Geologi Lapangan (Python)

Aplikasi web responsif berbasis **Python (Streamlit)** yang dapat digunakan di **Laptop** maupun **HP** untuk membantu kegiatan pemetaan geologi lapangan.

## Struktur File
- `app.py` — Aplikasi utama (tampilan Peta, Kompas, Form Singkapan & Foto, Struktur, Klasifikasi Kekar/Sesar, Ekspor CSV).
- `geology_calc.py` — Rumus perhitungan geologi (Arah mata angin, Haversine & Azimuth, UTM, Klasifikasi Sesar Rickard 1972, Analisis Kekar).
- `database.py` — Penyimpanan data lokal menggunakan SQLite (`geologic_data.db`).
- `image_utils.py` — Penambahan watermark waktu (timestamp) & koordinat pada foto singkapan.
- `requirements.txt` — Daftar library Python yang dibutuhkan.

## Cara Menjalankan di VS Code
1. Buka folder `GEOLOGIC` di VS Code.
2. Buka Terminal (`Ctrl + ~`).
3. Install library:
   ```bash
   pip install -r requirements.txt
   ```
4. Jalankan aplikasi:
   ```bash
   streamlit run app.py
   ```
5. Buka di browser laptop (otomatis terbuka) atau buka `Network URL` yang muncul di terminal pada browser HP (di jaringan Wi-Fi yang sama).
