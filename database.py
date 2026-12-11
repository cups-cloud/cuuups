"""
database.py
Modul pengelolaan database lokal SQLite untuk aplikasi GEOLOGIC.
Menyimpan data stasiun singkapan (outcrops) dan struktur geologi lapangan.
"""

# ==============================================================================
# TAHAP 1: IMPORT LIBRARY DATABASE DAN TABEL
# ==============================================================================
import os
import sqlite3
from datetime import datetime
from typing import Optional
import pandas as pd

NAMA_DB = "geologic_data.db"


# ==============================================================================
# TAHAP 2: KONEKSI DAN INISIALISASI TABEL DATABASE
# ==============================================================================
def get_connection() -> sqlite3.Connection:
    """Tahap 2.1: Membuka koneksi ke file database SQLite lokal."""
    conn = sqlite3.connect(NAMA_DB, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def inisialisasi_database() -> None:
    """
    Tahap 2.2: Membuat tabel singkapan dan tabel struktur geologi jika belum ada,
    lalu mengisi contoh data awal (dummy data) apabila database masih kosong.
    """
    conn = get_connection()
    cursor = conn.cursor()

    # Tahap 2.3: Buat tabel singkapan (Outcrop Logger)
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS singkapan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kode_sta TEXT UNIQUE NOT NULL,
            tanggal_waktu TEXT NOT NULL,
            nama_lokasi TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            elevasi REAL NOT NULL,
            litologi TEXT NOT NULL,
            warna_segar TEXT,
            warna_lapuk TEXT,
            tekstur TEXT,
            dimensi TEXT,
            deskripsi TEXT,
            foto_path TEXT,
            waktu_foto TEXT
        )
        """
    )

    # Tahap 2.4: Buat tabel struktur geologi lapangan
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS struktur (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kode_sta TEXT NOT NULL,
            tanggal_waktu TEXT NOT NULL,
            jenis_struktur TEXT NOT NULL,
            strike REAL NOT NULL,
            dip REAL NOT NULL,
            trend REAL,
            plunge REAL,
            pitch REAL,
            catatan TEXT,
            FOREIGN KEY (kode_sta) REFERENCES singkapan (kode_sta) ON DELETE CASCADE
        )
        """
    )

    conn.commit()

    # Tahap 2.5: Cek apakah tabel singkapan masih kosong; jika ya, isi data contoh
    jumlah = cursor.execute("SELECT COUNT(*) FROM singkapan").fetchone()[0]
    if jumlah == 0:
        _isi_data_contoh(conn)

    conn.close()


# ==============================================================================
# TAHAP 3: PENGISIAN DATA CONTOH (DUMMY DATA) UNTUK UJI COBA AWAL
# ==============================================================================
def _isi_data_contoh(conn: sqlite3.Connection) -> None:
    """Tahap 3.1: Menyisipkan 3 contoh stasiun singkapan & struktur geologi di sekitar Bandung."""
    waktu_sekarang = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    contoh_singkapan = [
        (
            "STA-01",
            waktu_sekarang,
            "Gawir Sesar Lembang - Tebing Keraton",
            -6.8341,
            107.6636,
            1210.0,
            "Breksi Vulkanik & Lava Andesit",
            "Abu-abu gelap",
            "Cokelat kemerahan",
            "Porfiritik - Fragmen menyudut",
            "Tinggi 12 m, Lebar 25 m",
            "Singkapan segar pada tebing gawir, ditemukan zona hancuran dan gores-garis (slickenside).",
            "",
            "",
        ),
        (
            "STA-02",
            waktu_sekarang,
            "Perbukitan Karst Citatah - Padalarang",
            -6.8369,
            107.4342,
            685.0,
            "Batugamping Terumbu (Formasi Rajamandala)",
            "Putih kekuningan",
            "Abu-abu kehitaman",
            "Bioklastik, kaya fosil koral & foraminifera",
            "Tinggi 18 m, Lebar 40 m",
            "Singkapan batugamping masif dengan kekar berpasangan yang jelas dan urat kalsit.",
            "",
            "",
        ),
        (
            "STA-03",
            waktu_sekarang,
            "Lembah Sungai Cikapundung",
            -6.8592,
            107.6285,
            845.0,
            "Tuf Pasiran & Batupasir Tufaan",
            "Abu-abu terang",
            "Cokelat kekuningan",
            "Sedang - kasar, pemilahan sedang",
            "Tinggi 5 m, Lebar 15 m",
            "Perlapisan sedimen vulkaniklastik cukup jelas dengan kemiringan landai ke arah selatan.",
            "",
            "",
        ),
    ]

    conn.executemany(
        """
        INSERT OR IGNORE INTO singkapan (
            kode_sta, tanggal_waktu, nama_lokasi, latitude, longitude, elevasi,
            litologi, warna_segar, warna_lapuk, tekstur, dimensi, deskripsi, foto_path, waktu_foto
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        contoh_singkapan,
    )

    contoh_struktur = [
        ("STA-01", waktu_sekarang, "Sesar (Fault)", 265.0, 72.0, 80.0, 14.0, 18.0, "Bidang sesar dengan gores-garis jelas, indikasi gerak sinistral turun."),
        ("STA-02", waktu_sekarang, "Kekar (Joint)", 35.0, 78.0, 0.0, 0.0, 0.0, "Set kekar 1: permukaan rata, tertutup rapat."),
        ("STA-02", waktu_sekarang, "Kekar (Joint)", 95.0, 82.0, 0.0, 0.0, 0.0, "Set kekar 2: berpotongan dengan set 1 membentuk sudut ~60°."),
        ("STA-03", waktu_sekarang, "Perlapisan (Bedding)", 105.0, 24.0, 0.0, 0.0, 0.0, "Perlapisan tuf pasiran berlapis baik."),
    ]

    conn.executemany(
        """
        INSERT INTO struktur (
            kode_sta, tanggal_waktu, jenis_struktur, strike, dip, trend, plunge, pitch, catatan
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        contoh_struktur,
    )
    conn.commit()


# ==============================================================================
# TAHAP 4: OPERASI CRUD (TAMBAH, BACA, HAPUS) DATA SINGKAPAN
# ==============================================================================
def tambah_singkapan(
    kode_sta: str,
    nama_lokasi: str,
    latitude: float,
    longitude: float,
    elevasi: float,
    litologi: str,
    warna_segar: str,
    warna_lapuk: str,
    tekstur: str,
    dimensi: str,
    deskripsi: str,
    foto_path: str = "",
    waktu_foto: str = "",
) -> tuple:
    """Tahap 4.1: Menyimpan data singkapan baru ke database SQLite."""
    conn = get_connection()
    waktu_simpan = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        conn.execute(
            """
            INSERT INTO singkapan (
                kode_sta, tanggal_waktu, nama_lokasi, latitude, longitude, elevasi,
                litologi, warna_segar, warna_lapuk, tekstur, dimensi, deskripsi, foto_path, waktu_foto
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                kode_sta.strip().upper(),
                waktu_simpan,
                nama_lokasi.strip(),
                float(latitude),
                float(longitude),
                float(elevasi),
                litologi.strip(),
                warna_segar.strip(),
                warna_lapuk.strip(),
                tekstur.strip(),
                dimensi.strip(),
                deskripsi.strip(),
                foto_path,
                waktu_foto,
            ),
        )
        conn.commit()
        return True, f"Data singkapan {kode_sta.upper()} berhasil disimpan!"
    except sqlite3.IntegrityError:
        return False, f"Kode stasiun '{kode_sta.upper()}' sudah terdaftar. Gunakan kode STA yang berbeda."
    finally:
        conn.close()


def ambil_semua_singkapan() -> pd.DataFrame:
    """Tahap 4.2: Mengambil seluruh data singkapan dalam format Pandas DataFrame."""
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM singkapan ORDER BY id DESC", conn)
    conn.close()
    return df


def hapus_singkapan(kode_sta: str) -> None:
    """Tahap 4.3: Menghapus data singkapan beserta foto dan struktur terkait."""
    conn = get_connection()
    row = conn.execute("SELECT foto_path FROM singkapan WHERE kode_sta = ?", (kode_sta,)).fetchone()
    if row and row["foto_path"] and os.path.exists(row["foto_path"]):
        try:
            os.remove(row["foto_path"])
        except OSError:
            pass
    conn.execute("DELETE FROM struktur WHERE kode_sta = ?", (kode_sta,))
    conn.execute("DELETE FROM singkapan WHERE kode_sta = ?", (kode_sta,))
    conn.commit()
    conn.close()


# ==============================================================================
# TAHAP 5: OPERASI CRUD (TAMBAH, BACA, HAPUS) DATA STRUKTUR GEOLOGI
# ==============================================================================
def tambah_struktur(
    kode_sta: str,
    jenis_struktur: str,
    strike: float,
    dip: float,
    trend: Optional[float],
    plunge: Optional[float],
    pitch: Optional[float],
    catatan: str,
) -> None:
    """Tahap 5.1: Menyimpan satu baris pengukuran struktur geologi ke database."""
    conn = get_connection()
    waktu_simpan = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        """
        INSERT INTO struktur (
            kode_sta, tanggal_waktu, jenis_struktur, strike, dip, trend, plunge, pitch, catatan
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            kode_sta,
            waktu_simpan,
            jenis_struktur,
            float(strike),
            float(dip),
            float(trend) if trend is not None else 0.0,
            float(plunge) if plunge is not None else 0.0,
            float(pitch) if pitch is not None else 0.0,
            catatan.strip(),
        ),
    )
    conn.commit()
    conn.close()


def ambil_semua_struktur(kode_sta: Optional[str] = None) -> pd.DataFrame:
    """Tahap 5.2: Mengambil data struktur (semua atau difilter per kode STA)."""
    conn = get_connection()
    if kode_sta and kode_sta != "Semua Stasiun":
        df = pd.read_sql_query(
            "SELECT * FROM struktur WHERE kode_sta = ? ORDER BY id DESC",
            conn,
            params=(kode_sta,),
        )
    else:
        df = pd.read_sql_query("SELECT * FROM struktur ORDER BY id DESC", conn)
    conn.close()
    return df


def hapus_struktur(id_struktur: int) -> None:
    """Tahap 5.3: Menghapus satu baris data struktur berdasarkan ID."""
    conn = get_connection()
    conn.execute("DELETE FROM struktur WHERE id = ?", (int(id_struktur),))
    conn.commit()
    conn.close()
