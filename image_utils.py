"""
image_utils.py
Modul pengolahan foto singkapan geologi:
Menempelkan watermark waktu pengambilan (timestamp), kode STA, koordinat, dan elevasi.
"""

# ==============================================================================
# TAHAP 1: IMPORT LIBRARY PENGOLAHAN GAMBAR
# ==============================================================================
import io
import os
from datetime import datetime
from typing import Optional
from PIL import Image, ImageDraw, ImageFont

FOLDER_FOTO = os.path.join("uploads", "photos")


# ==============================================================================
# TAHAP 2: FUNGSI PEMBANTU MEMUAT FONT SECARA AMAN DI SEMUA OS
# ==============================================================================
def _muat_font(ukuran_px: int):
    """Tahap 2.1: Mencoba memuat font default sesuai versi Pillow yang terpasang."""
    try:
        return ImageFont.load_default(size=ukuran_px)
    except TypeError:
        return ImageFont.load_default()


# ==============================================================================
# TAHAP 3: PROSES WATERMARK TIMESTAMP & PENYIMPANAN FOTO SINGKAPAN
# ==============================================================================
def simpan_foto_dengan_watermark(
    file_bytes: bytes,
    kode_sta: str,
    latitude: float,
    longitude: float,
    elevasi: float,
    waktu_ambil: Optional[str] = None,
) -> str:
    """
    Tahap 3.1: Membuka foto dari kamera HP atau upload laptop, menempelkan
    kotak informasi (STA, waktu pengambilan, koordinat, elevasi), lalu menyimpannya.
    """
    os.makedirs(FOLDER_FOTO, exist_ok=True)

    if not waktu_ambil:
        waktu_ambil = datetime.now().strftime("%Y-%m-%d %H:%M:%S WIB")

    # Tahap 3.2: Buka gambar dan konversi ke RGB
    gambar = Image.open(io.BytesIO(file_bytes)).convert("RGBA")
    lebar, tinggi = gambar.size

    # Batasi lebar maksimal agar ukuran file ringan untuk lapangan
    if lebar > 1600:
        rasio = 1600 / float(lebar)
        gambar = gambar.resize((1600, int(tinggi * rasio)), Image.Resampling.LANCZOS)
        lebar, tinggi = gambar.size

    # Tahap 3.3: Buat lapisan transparan untuk kotak watermark di bagian bawah
    overlay = Image.new("RGBA", gambar.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    ukuran_font = max(14, int(lebar * 0.022))
    font = _muat_font(ukuran_font)

    baris_teks = [
        f"GEOLOGIC | {kode_sta} | {waktu_ambil}",
        f"Koordinat: {latitude:.6f}, {longitude:.6f} | Elevasi: {elevasi:.1f} mdpl",
    ]

    tinggi_kotak = int(ukuran_font * 3.4)
    y_mulai = max(0, tinggi - tinggi_kotak)

    # Gambar kotak latar belakang hitam semi-transparan
    draw.rectangle([(0, y_mulai), (lebar, tinggi)], fill=(15, 23, 42, 185))

    # Tulis teks watermark berwarna kuning-putih agar kontras
    padding_x = int(lebar * 0.02)
    draw.text((padding_x, y_mulai + int(ukuran_font * 0.45)), baris_teks[0], fill=(245, 158, 11, 255), font=font)
    draw.text((padding_x, y_mulai + int(ukuran_font * 1.75)), baris_teks[1], fill=(248, 250, 252, 255), font=font)

    # Tahap 3.4: Gabungkan lapisan dan simpan sebagai file JPEG
    hasil = Image.alpha_composite(gambar, overlay).convert("RGB")
    nama_aman = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in kode_sta)
    nama_file = f"{nama_aman}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    path_simpan = os.path.join(FOLDER_FOTO, nama_file)
    hasil.save(path_simpan, format="JPEG", quality=88)

    return path_simpan
