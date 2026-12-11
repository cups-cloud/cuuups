"""
geology_calc.py
Modul perhitungan geologi lapangan untuk aplikasi GEOLOGIC:
- Penentuan arah mata angin & kuadran bearing
- Perhitungan Azimuth & jarak (Haversine)
- Perkiraan konversi koordinat ke UTM
- Klasifikasi Sesar (Rickard, 1972)
- Klasifikasi Kekar (Conjugate Joints & Ciri Lapangan)
- Visualisasi Kompas SVG
"""

# ==============================================================================
# TAHAP 1: IMPORT LIBRARY MATEMATIKA DAN KONSTANTA GEODESI
# ==============================================================================
import math
from typing import Dict, Tuple, Any

# Radius rata-rata bumi dalam meter (WGS84)
RADIUS_BUMI_M = 6371000.0


# ==============================================================================
# TAHAP 2: PENENTUAN ARAH MATA ANGIN DAN KUADRAN BEARING
# ==============================================================================
def normalisasi_sudut(sudut: float) -> float:
    """Tahap 2.1: Memastikan sudut selalu berada dalam rentang 0 sampai < 360 derajat."""
    return sudut % 360.0


def sudut_ke_arah_mata_angin(azimuth: float) -> Tuple[str, str]:
    """
    Tahap 2.2: Mengonversi sudut azimuth (0-360 derajat) ke 16 arah mata angin
    dalam kode internasional (N, NNE, NE, dst.) dan nama Bahasa Indonesia.
    """
    az = normalisasi_sudut(azimuth)
    daftar_arah = [
        ("N", "Utara"),
        ("NNE", "Utara - Timur Laut"),
        ("NE", "Timur Laut"),
        ("ENE", "Timur - Timur Laut"),
        ("E", "Timur"),
        ("ESE", "Timur - Tenggara"),
        ("SE", "Tenggara"),
        ("SSE", "Selatan - Tenggara"),
        ("S", "Selatan"),
        ("SSW", "Selatan - Barat Daya"),
        ("SW", "Barat Daya"),
        ("WSW", "Barat - Barat Daya"),
        ("W", "Barat"),
        ("WNW", "Barat - Barat Laut"),
        ("NW", "Barat Laut"),
        ("NNW", "Utara - Barat Laut"),
    ]
    indeks = int((az + 11.25) // 22.5) % 16
    return daftar_arah[indeks]


def azimuth_ke_kuadran(azimuth: float) -> str:
    """
    Tahap 2.3: Mengonversi format Azimuth (0-360°) menjadi format Kuadran/Bearing
    yang lazim dipakai di kompas geologi (contoh: N 45.0° E).
    """
    az = normalisasi_sudut(azimuth)
    if 0 <= az < 90:
        return f"N {az:.1f}° E"
    elif 90 <= az < 180:
        return f"S {180.0 - az:.1f}° E"
    elif 180 <= az < 270:
        return f"S {az - 180.0:.1f}° W"
    else:
        return f"N {360.0 - az:.1f}° W"


def hitung_back_azimuth(azimuth: float) -> float:
    """Tahap 2.4: Menghitung Back Azimuth (arah kebalikan 180 derajat)."""
    return normalisasi_sudut(azimuth + 180.0)


# ==============================================================================
# TAHAP 3: KALKULATOR AZIMUTH DAN JARAK ANTAR DUA KOORDINAT (HAVERSINE)
# ==============================================================================
def hitung_azimuth_dan_jarak(
    lat1: float, lon1: float, lat2: float, lon2: float
) -> Dict[str, Any]:
    """
    Tahap 3.1: Menghitung Forward Azimuth, Back Azimuth, arah mata angin,
    dan jarak horizontal (meter & kilometer) dari Titik A ke Titik B.
    """
    # Konversi koordinat derajat ke radian
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    # Tahap 3.2: Hitung jarak menggunakan rumus Haversine
    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    jarak_meter = RADIUS_BUMI_M * c

    # Tahap 3.3: Hitung Forward Azimuth
    y = math.sin(delta_lambda) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(
        delta_lambda
    )
    azimuth_rad = math.atan2(y, x)
    forward_azimuth = normalisasi_sudut(math.degrees(azimuth_rad))
    back_azimuth = hitung_back_azimuth(forward_azimuth)
    kode_arah, nama_arah = sudut_ke_arah_mata_angin(forward_azimuth)

    return {
        "forward_azimuth": round(forward_azimuth, 2),
        "back_azimuth": round(back_azimuth, 2),
        "kuadran": azimuth_ke_kuadran(forward_azimuth),
        "kode_arah": kode_arah,
        "nama_arah": nama_arah,
        "jarak_meter": round(jarak_meter, 2),
        "jarak_km": round(jarak_meter / 1000.0, 4),
    }


# ==============================================================================
# TAHAP 4: KONVERSI KOORDINAT DECIMAL DEGREES KE UTM (WGS84)
# ==============================================================================
def latlon_ke_utm(lat: float, lon: float) -> Dict[str, Any]:
    """
    Tahap 4.1: Mengonversi koordinat Geografis (Latitude, Longitude) ke UTM
    untuk mempermudah pencatatan di peta topografi geologi (RBI/Bakosurtanal).
    """
    a = 6378137.0  # Semi-major axis WGS84
    f = 1 / 298.257223563
    k0 = 0.9996
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)

    zona_angka = int((lon + 180) / 6) + 1
    belahan = "S" if lat < 0 else "N"
    lon_pusat = (zona_angka - 1) * 6 - 180 + 3

    lat_rad = math.radians(lat)
    lon_rad = math.radians(lon)
    lon_pusat_rad = math.radians(lon_pusat)

    N = a / math.sqrt(1 - e2 * math.sin(lat_rad) ** 2)
    T = math.tan(lat_rad) ** 2
    C = ep2 * math.cos(lat_rad) ** 2
    A = math.cos(lat_rad) * (lon_rad - lon_pusat_rad)

    M = a * (
        (1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256) * lat_rad
        - (3 * e2 / 8 + 3 * e2**2 / 32 + 45 * e2**3 / 1024) * math.sin(2 * lat_rad)
        + (15 * e2**2 / 256 + 45 * e2**3 / 1024) * math.sin(4 * lat_rad)
        - (35 * e2**3 / 3072) * math.sin(6 * lat_rad)
    )

    easting = (
        k0
        * N
        * (
            A
            + (1 - T + C) * A**3 / 6
            + (5 - 18 * T + T**2 + 72 * C - 58 * ep2) * A**5 / 120
        )
        + 500000.0
    )

    northing = k0 * (
        M
        + N
        * math.tan(lat_rad)
        * (
            A**2 / 2
            + (5 - T + 9 * C + 4 * C**2) * A**4 / 24
            + (61 - 58 * T + T**2 + 600 * C - 330 * ep2) * A**6 / 720
        )
    )

    if lat < 0:
        northing += 10000000.0

    return {
        "zona": f"{zona_angka}{belahan}",
        "easting": round(easting, 2),
        "northing": round(northing, 2),
    }


# ==============================================================================
# TAHAP 5: KLASIFIKASI SESAR BERDASARKAN KLASIFIKASI RICKARD (1972)
# ==============================================================================
def klasifikasi_sesar_rickard(
    dip: float,
    pitch: float,
    gerak_vertikal: str,
    gerak_lateral: str,
) -> Dict[str, str]:
    """
    Tahap 5.1: Menentukan jenis sesar berdasarkan diagram klasifikasi Rickard (1972).
    Parameter:
    - dip            : Sudut kemiringan bidang sesar (0° - 90°)
    - pitch          : Sudut rake/pitch gores-garis (slickenside) pada bidang sesar (0° - 90°)
    - gerak_vertikal : "Normal" (Turun) atau "Reverse" (Naik)
    - gerak_lateral  : "Dextral" (Kanan / Right) atau "Sinistral" (Kiri / Left)
    """
    # Tahap 5.2: Normalisasi input
    dip = max(0.0, min(90.0, float(dip)))
    pitch = max(0.0, min(90.0, float(pitch)))
    arah_lateral = "Right" if gerak_lateral.lower().startswith("d") else "Left"
    label_lateral_id = "Menganan (Dextral)" if arah_lateral == "Right" else "Mengiri (Sinistral)"
    is_normal = gerak_vertikal.lower().startswith("n")

    # Tahap 5.3: Penentuan nama sesar berdasarkan rentang Dip & Pitch (Rickard, 1972)
    # 1. Dominan Strike-Slip (Pitch 0° - 10°)
    if pitch <= 10.0:
        if dip >= 80.0:
            nama_sesar = f"{arah_lateral} Slip Fault"
            nama_id = f"Sesar Mendatar {label_lateral_id}"
            mekanisme = "Pergerakan hampir murni mendatar pada bidang sesar yang sangat curam hingga vertikal."
        else:
            awalan = "Normal" if is_normal else "Reverse"
            nama_sesar = f"{arah_lateral} Slip Fault (Bidang Miring / {awalan} Component)"
            nama_id = f"Sesar Mendatar {label_lateral_id} Berkemiringan Sedang-Curam"
            mekanisme = "Dominan geser mendatar dengan bidang sesar miring (dip < 80°)."

    # 2. Strike-Slip dengan sedikit komponen Dip-Slip (Pitch 10° - 45°)
    elif 10.0 < pitch < 45.0:
        if is_normal:
            if dip < 45.0:
                nama_sesar = f"{arah_lateral} Lag Slip Fault"
                nama_id = f"Sesar Mendatar {label_lateral_id} Turun Landai (Oblique)"
            else:
                nama_sesar = f"{arah_lateral} Normal Slip Fault"
                nama_id = f"Sesar Mendatar {label_lateral_id} Turun (Oblique)"
            mekanisme = "Kombinasi sesar mendatar (dominan) disertai gerak turun pada hanging wall."
        else:
            if dip < 45.0:
                nama_sesar = f"{arah_lateral} Thrust Slip Fault"
                nama_id = f"Sesar Mendatar {label_lateral_id} Anjak/Naik Landai (Oblique)"
            else:
                nama_sesar = f"{arah_lateral} Reverse Slip Fault"
                nama_id = f"Sesar Mendatar {label_lateral_id} Naik (Oblique)"
            mekanisme = "Kombinasi sesar mendatar (dominan) disertai gerak naik pada hanging wall."

    # 3. Dip-Slip dengan komponen Strike-Slip (Pitch 45° - 80°)
    elif 45.0 <= pitch < 80.0:
        if is_normal:
            if dip < 45.0:
                nama_sesar = f"Lag {arah_lateral} Slip Fault"
                nama_id = f"Sesar Turun Landai {label_lateral_id} (Oblique)"
            else:
                nama_sesar = f"Normal {arah_lateral} Slip Fault"
                nama_id = f"Sesar Turun {label_lateral_id} (Oblique)"
            mekanisme = "Dominan sesar turun (ekstensional) dengan komponen gerak mendatar yang signifikan."
        else:
            if dip < 45.0:
                nama_sesar = f"Thrust {arah_lateral} Slip Fault"
                nama_id = f"Sesar Anjak/Naik Landai {label_lateral_id} (Oblique)"
            else:
                nama_sesar = f"Reverse {arah_lateral} Slip Fault"
                nama_id = f"Sesar Naik {label_lateral_id} (Oblique)"
            mekanisme = "Dominan sesar naik (kompresional) dengan komponen gerak mendatar yang signifikan."

    # 4. Dominan Dip-Slip (Pitch 80° - 90°)
    else:
        if is_normal:
            if dip < 45.0:
                nama_sesar = "Lag Fault (Low-Angle Normal Slip Fault)"
                nama_id = "Sesar Turun Landai (Lag Fault)"
                mekanisme = "Hanging wall bergerak turun secara dominan di atas bidang sesar yang landai (dip < 45°)."
            else:
                nama_sesar = "Normal Slip Fault"
                nama_id = "Sesar Turun (Normal Fault)"
                mekanisme = "Hanging wall bergerak turun secara dominan akibat rezim tegasan ekstensional."
        else:
            if dip < 45.0:
                nama_sesar = "Thrust Slip Fault"
                nama_id = "Sesar Anjak / Sesar Naik Landai (Thrust Fault)"
                mekanisme = "Hanging wall bergerak naik di atas bidang sesar yang landai (dip < 45°) akibat gaya kompresi kuat."
            else:
                nama_sesar = "Reverse Slip Fault"
                nama_id = "Sesar Naik (Reverse Fault)"
                mekanisme = "Hanging wall bergerak naik secara dominan pada bidang sesar curam akibat rezim kompresional."

    # Tahap 5.4: Kategori sudut dip untuk informasi tambahan
    if dip < 45.0:
        kategori_dip = "Landai (Low-Angle, < 45°)"
    elif dip < 80.0:
        kategori_dip = "Curam (High-Angle, 45° - 80°)"
    else:
        kategori_dip = "Sangat Curam / Hampir Vertikal (≥ 80°)"

    return {
        "nama_sesar": nama_sesar,
        "nama_indonesia": nama_id,
        "kategori_dip": kategori_dip,
        "mekanisme": mekanisme,
        "referensi": "Klasifikasi Sesar Rickard (1972)",
    }


# ==============================================================================
# TAHAP 6: KLASIFIKASI KEKAR (CONJUGATE JOINTS & CIRI LAPANGAN)
# ==============================================================================
def _strike_dip_ke_vektor_normal(strike_deg: float, dip_deg: float) -> Tuple[float, float, float]:
    """
    Tahap 6.1: Mengonversi Strike (konvensi Right-Hand Rule) dan Dip bidang
    menjadi vektor normal 3D (Timur=x, Utara=y, Atas=z).
    """
    dip_dir_rad = math.radians(normalisasi_sudut(strike_deg + 90.0))
    dip_rad = math.radians(dip_deg)

    # Vektor normal mengarah ke atas (upper hemisphere)
    nx = math.sin(dip_rad) * math.sin(dip_dir_rad)
    ny = math.sin(dip_rad) * math.cos(dip_dir_rad)
    nz = math.cos(dip_rad)
    return (nx, ny, nz)


def analisis_pasangan_kekar(
    strike1: float, dip1: float, strike2: float, dip2: float
) -> Dict[str, Any]:
    """
    Tahap 6.2: Menganalisis pasangan bidang kekar (Set 1 & Set 2) secara 3D:
    - Menghitung sudut lancip antar dua bidang kekar (2θ)
    - Mengestimasi jenis kekar berdasarkan sudut perpotongan
    - Menghitung estimasi arah tegasan utama maksimum (σ1) secara 2D (azimuth bisektor lancip)
    """
    n1 = _strike_dip_ke_vektor_normal(strike1, dip1)
    n2 = _strike_dip_ke_vektor_normal(strike2, dip2)

    # Perkalian titik (dot product) vektor normal untuk mendapatkan sudut dihedral
    dot_val = n1[0] * n2[0] + n1[1] * n2[1] + n1[2] * n2[2]
    dot_clamped = max(-1.0, min(1.0, abs(dot_val)))
    sudut_lancip = math.degrees(math.acos(dot_clamped))

    # Tahap 6.3: Estimasi arah tegasan utama (σ1) sebagai garis bagi sudut lancip strike
    s1 = strike1 % 180.0
    s2 = strike2 % 180.0
    selisih = abs(s1 - s2)
    if selisih <= 90.0:
        sigma1_az = (s1 + s2) / 2.0
    else:
        sigma1_az = ((s1 + s2 + 180.0) / 2.0) % 180.0

    kode_sigma1, nama_sigma1 = sudut_ke_arah_mata_angin(sigma1_az)
    kode_lawan, _ = sudut_ke_arah_mata_angin(hitung_back_azimuth(sigma1_az))

    # Tahap 6.4: Interpretasi jenis kekar berdasarkan sudut perpotongan (2θ)
    if 45.0 <= sudut_lancip <= 75.0:
        jenis = "Shear Joint (Kekar Gerus - Pasangan Konjugat Ideal)"
        penjelasan = (
            f"Sudut lancip perpotongan sebesar {sudut_lancip:.1f}° berada pada rentang ideal "
            "hukum Mohr-Coulomb (~60°). Kedua set kekar sangat kuat mengindikasikan pasangan "
            "Kekar Gerus (Conjugate Shear Joints) akibat gaya kompresi."
        )
    elif 20.0 <= sudut_lancip < 45.0:
        jenis = "Shear Joint (Kekar Gerus Sudut Tajam) / Transisi Extension"
        penjelasan = (
            f"Sudut perpotongan sebesar {sudut_lancip:.1f}° tergolong sempit. Umumnya terbentuk "
            "pada batuan getas (brittle) dengan sudut geser dalam tinggi atau merupakan kekar hibrida "
            "(hybrid shear-extension)."
        )
    elif sudut_lancip < 20.0:
        jenis = "Set Kekar Sejajar (Sub-Parallel: Extension / Release Joint)"
        penjelasan = (
            f"Sudut antar bidang sangat kecil ({sudut_lancip:.1f}°), sehingga kedua bidang cenderung "
            "merupakan satu set kekar yang sama (sejajar), umumnya berupa Extension Joint atau Release Joint."
        )
    else:
        jenis = "Orthogonal / Cross Joints (75° - 90°)"
        penjelasan = (
            f"Sudut perpotongan mendekati tegak lurus ({sudut_lancip:.1f}°). Umumnya merupakan kombinasi "
            "Extension Joint dan Release Joint yang saling tegak lurus (sistem kekar ortogonal), "
            "bukan pasangan shear joint murni."
        )

    return {
        "sudut_lancip": round(sudut_lancip, 2),
        "jenis_kekar": jenis,
        "penjelasan": penjelasan,
        "sigma1_azimuth": round(sigma1_az, 1),
        "sigma1_arah": f"N {sigma1_az:.1f}° E ({kode_sigma1} - {kode_lawan})",
    }


def klasifikasi_kekar_ciri_lapangan(
    pola: str,
    permukaan: str,
    isian_mineral: str,
    batuan_induk: str,
) -> Dict[str, str]:
    """
    Tahap 6.5: Klasifikasi jenis kekar berdasarkan ciri morfologi & lapangan
    (Billings, 1972 / klasifikasi genetik kekar lapangan).
    """
    if pola == "Poligonal / Tiang (Kolom)" and batuan_induk == "Batuan Beku (Vulkanik/Intrusi)":
        return {
            "jenis_kekar": "Columnar Joint (Kekar Tiang / Kekar Pendinginan)",
            "genesis": "Kekar Non-Tektonik (Kontraksi Pendinginan)",
            "penjelasan": (
                "Terbentuk akibat penyusutan volume saat pendinginan lava atau magma dangkal "
                "secara relatif cepat dan merata, membentuk rekahan poligonal (umumnya heksagonal)."
            ),
        }

    if pola == "Melengkung Mengikuti Topografi / Lembaran":
        return {
            "jenis_kekar": "Sheet Joint (Kekar Lembar / Exfoliation Joint)",
            "genesis": "Kekar Non-Tektonik (Unloading / Pengurangan Beban)",
            "penjelasan": (
                "Terbentuk akibat pengurangan beban batuan di atasnya (erosi/exhumation), "
                "sehingga batuan mengembang dan retak sejajar permukaan topografi."
            ),
        }

    if pola == "Berpotongan Membentuk Sudut Lancip (Pola X)" and permukaan == "Rata, Licin, dan Tertutup Rapat":
        return {
            "jenis_kekar": "Shear Joint (Kekar Gerus)",
            "genesis": "Kekar Tektonik (Gaya Kompresi)",
            "penjelasan": (
                "Kekar gerus dicirikan oleh bidang yang relatif lurus, rata, tertutup rapat, "
                "dan sering muncul berpasangan membentuk sudut lancip (~60°)."
            ),
        }

    if isian_mineral == "Terbuka / Terisi Urat Mineral (Kalsit/Kuarsa)" or permukaan == "Kasar, Tidak Rata, atau Bergelombang":
        if pola == "Tegak Lurus Sumbu Lipatan / Sejajar Tegasan Utama":
            return {
                "jenis_kekar": "Extension Joint (Kekar Tarik / Gash Fracture)",
                "genesis": "Kekar Tektonik (Tegasan Tarik Tegak Lurus σ3)",
                "penjelasan": (
                    "Terbentuk sejajar arah tegasan utama (σ1) dengan bukaan tegak lurus σ3. "
                    "Permukaannya cenderung kasar, terbuka, dan sering terisi mineral sekunder (vein)."
                ),
            }
        return {
            "jenis_kekar": "Release Joint (Kekar Rilis / Tension Joint)",
            "genesis": "Kekar Tektonik (Pelepasan Gaya Setelah Kompresi)",
            "penjelasan": (
                "Terbentuk ketika gaya kompresi utama hilang/berkurang sehingga batuan mengalami "
                "relaksasi dan membentuk rekahan terbuka tegak lurus arah gaya kompresi sebelumnya."
            ),
        }

    return {
        "jenis_kekar": "Shear / Hybrid Joint (Perlu Konfirmasi Pasangan Sudut)",
        "genesis": "Kekar Tektonik",
        "penjelasan": (
            "Menunjukkan karakteristik kekar tektonik. Ukur minimal 2 set kekar (Strike/Dip) "
            "dan gunakan tab Analisis Pasangan Kekar untuk memastikan sudut perpotongan."
        ),
    }


# ==============================================================================
# TAHAP 7: VISUALISASI KOMPAS DIGITAL BERBASIS SVG
# ==============================================================================
def buat_svg_kompas(azimuth: float, ukuran: int = 240) -> str:
    """
    Tahap 7.1: Membuat gambar kompas digital berbasis SVG yang tajam di layar
    HP maupun laptop, menunjukkan jarum merah ke arah Azimuth target.
    """
    az = normalisasi_sudut(azimuth)
    kode_arah, nama_arah = sudut_ke_arah_mata_angin(az)
    return f"""
    <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; padding:8px;">
      <svg width="{ukuran}" height="{ukuran}" viewBox="0 0 240 240" xmlns="http://www.w3.org/2000/svg">
        <circle cx="120" cy="120" r="108" fill="#1e293b" stroke="#f59e0b" stroke-width="4"/>
        <circle cx="120" cy="120" r="94" fill="none" stroke="#475569" stroke-width="1.5" stroke-dasharray="4 4"/>
        <text x="120" y="34" text-anchor="middle" fill="#ef4444" font-size="18" font-weight="bold" font-family="sans-serif">N</text>
        <text x="208" y="126" text-anchor="middle" fill="#e2e8f0" font-size="16" font-weight="bold" font-family="sans-serif">E</text>
        <text x="120" y="216" text-anchor="middle" fill="#e2e8f0" font-size="16" font-weight="bold" font-family="sans-serif">S</text>
        <text x="32" y="126" text-anchor="middle" fill="#e2e8f0" font-size="16" font-weight="bold" font-family="sans-serif">W</text>
        <text x="180" y="62" text-anchor="middle" fill="#94a3b8" font-size="11" font-family="sans-serif">NE</text>
        <text x="180" y="186" text-anchor="middle" fill="#94a3b8" font-size="11" font-family="sans-serif">SE</text>
        <text x="60" y="186" text-anchor="middle" fill="#94a3b8" font-size="11" font-family="sans-serif">SW</text>
        <text x="60" y="62" text-anchor="middle" fill="#94a3b8" font-size="11" font-family="sans-serif">NW</text>
        <g transform="rotate({az:.2f} 120 120)">
          <polygon points="120,44 128,120 112,120" fill="#ef4444"/>
          <polygon points="120,196 128,120 112,120" fill="#cbd5e1"/>
        </g>
        <circle cx="120" cy="120" r="8" fill="#f59e0b" stroke="#0f172a" stroke-width="2"/>
      </svg>
      <div style="margin-top:6px; font-weight:700; font-size:15px; color:#f59e0b;">
        {az:.1f}° ({kode_arah} — {nama_arah})
      </div>
    </div>
    """
